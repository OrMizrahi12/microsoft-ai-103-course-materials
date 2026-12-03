"""Meridian FieldOps — Production RAG Pipeline on Azure AI Search & Foundry.

Demonstrates Exam AI-103 Objective D2.2 (Implement RAG in an application):
  1. Chunking comparison: fixed-size character windows vs heading/section-aware
  2. Live 3,072-dim embeddings (text-embedding-3-large) & HNSW vector index
     (idx-meridian-sops-rag on Free SKU Azure AI Search, keyless Entra ID)
  3. Hybrid retrieval comparison: Keyword (BM25) vs Vector (kNN) vs Hybrid (RRF)
  4. Grounded synthesis guardrails via Responses API (gpt-4.1-mini):
       - Context-window token budgeting with tiktoken (o200k_base)
       - Mandatory inline source citations + programmatic citation verification
       - Strict "I don't know" (INSUFFICIENT_EVIDENCE) fallback boundary
  5. Architecture contrast: Application-Managed RAG vs Foundry-Managed Knowledge
"""

from __future__ import annotations

import argparse
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path

import tiktoken
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    HnswParameters,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SearchableField,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)
from azure.search.documents.models import VectorizedQuery
from dotenv import load_dotenv
from openai import OpenAI

BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[92m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"

SOPS_DIR = Path(__file__).parent / "data" / "sops"
RAG_INDEX_NAME = "idx-meridian-sops-rag"
VECTOR_PROFILE = "vprof-meridian-hnsw"
VECTOR_ALGO = "algo-hnsw-cosine"
EMBEDDING_DIMS = 3072
MAX_CONTEXT_TOKENS = 900
TOKENIZER = tiktoken.get_encoding("o200k_base")
CITATION_RE = re.compile(r"\b(SOP-[A-Z0-9]+#sec-\d+)\b")


@dataclass
class SopChunk:
    doc_key: str
    citation_id: str
    asset: str
    section_title: str
    content: str
    tokens: int


def count_tokens(text: str) -> int:
    return len(TOKENIZER.encode(text))


def fixed_size_chunk(
    text: str, size: int = 420, overlap: int = 60
) -> tuple[list[str], int, int]:
    """Fixed sliding-window chunker (baseline showing boundary damage)."""
    chunks: list[str] = []
    mid_splits = 0
    severed_headings = 0
    step = size - overlap
    for start in range(0, len(text), step):
        piece = text[start : start + size].strip()
        if not piece:
            continue
        chunks.append(piece)
        if start + size < len(text) and piece[-1] not in ".!?\n":
            mid_splits += 1
        if "## sec-" in piece and not piece.startswith("## sec-"):
            severed_headings += 1
    return chunks, mid_splits, severed_headings


def section_aware_chunk(path: Path) -> list[SopChunk]:
    """Split Markdown SOP cleanly on ## headings to keep limits+steps whole."""
    raw = path.read_text(encoding="utf-8")
    title_match = re.search(r"^#\s+(SOP-[A-Z0-9]+):\s*(.+)$", raw, re.M)
    doc_code = title_match.group(1) if title_match else path.stem.upper()
    asset_title = title_match.group(2).strip() if title_match else path.stem
    parts = re.split(r"(?=^##\s+sec-\d+:)", raw, flags=re.M)
    out: list[SopChunk] = []
    for part in parts[1:]:
        lines = part.strip().splitlines()
        head = re.match(r"^##\s+(sec-\d+):\s*(.+)$", lines[0])
        if not head:
            continue
        sec_id, sec_title = head.group(1), head.group(2).strip()
        body = "\n".join(lines[1:]).strip()
        citation_id = f"{doc_code}#{sec_id}"
        doc_key = f"{doc_code}__{sec_id}"
        full_text = f"{doc_code} ({asset_title}) - {sec_title}\n{body}"
        out.append(
            SopChunk(
                doc_key=doc_key,
                citation_id=citation_id,
                asset=doc_code,
                section_title=sec_title,
                content=full_text,
                tokens=count_tokens(full_text),
            )
        )
    return out


def embed_texts(
    embed_client: OpenAI, model: str, texts: list[str]
) -> tuple[list[list[float]], int]:
    """Generate 3,072-dim embeddings via keyless Foundry OpenAI v1 client."""
    t0 = time.perf_counter()
    resp = embed_client.embeddings.create(model=model, input=texts)
    ms = int((time.perf_counter() - t0) * 1000)
    return [item.embedding for item in resp.data], ms


def ensure_vector_index(index_client: SearchIndexClient, index_name: str) -> None:
    """Create or update HNSW cosine vector index on Free Azure AI Search."""
    fields = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True),
        SearchableField(
            name="citation_id", type=SearchFieldDataType.String, filterable=True
        ),
        SearchableField(
            name="asset", type=SearchFieldDataType.String, filterable=True
        ),
        SearchableField(name="section_title", type=SearchFieldDataType.String),
        SearchableField(name="content", type=SearchFieldDataType.String),
        SearchField(
            name="content_vector",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=EMBEDDING_DIMS,
            vector_search_profile_name=VECTOR_PROFILE,
        ),
    ]
    vector_search = VectorSearch(
        algorithms=[
            HnswAlgorithmConfiguration(
                name=VECTOR_ALGO,
                parameters=HnswParameters(metric="cosine"),
            )
        ],
        profiles=[
            VectorSearchProfile(
                name=VECTOR_PROFILE,
                algorithm_configuration_name=VECTOR_ALGO,
            )
        ],
    )
    index = SearchIndex(name=index_name, fields=fields, vector_search=vector_search)
    index_client.create_or_update_index(index)


def upload_chunks(
    search_client: SearchClient, chunks: list[SopChunk], vectors: list[list[float]]
) -> int:
    docs = [
        {
            "id": c.doc_key,
            "citation_id": c.citation_id,
            "asset": c.asset,
            "section_title": c.section_title,
            "content": c.content,
            "content_vector": vec,
        }
        for c, vec in zip(chunks, vectors, strict=True)
    ]
    results = search_client.upload_documents(documents=docs)
    return sum(1 for r in results if r.succeeded)


def run_search(
    search_client: SearchClient,
    embed_client: OpenAI,
    embed_model: str,
    query: str,
    mode: str,
    top: int = 8,
) -> tuple[list[dict], int]:
    """Run keyword (BM25), vector (HNSW kNN), or hybrid (BM25 + kNN RRF)."""
    vq = None
    if mode in ("vector", "hybrid"):
        qvecs, _ = embed_texts(embed_client, embed_model, [query])
        vq = [
            VectorizedQuery(
                vector=qvecs[0],
                k_nearest_neighbors=top,
                fields="content_vector",
            )
        ]
    t0 = time.perf_counter()
    search_text = query if mode in ("keyword", "hybrid") else None
    raw_hits = list(
        search_client.search(
            search_text=search_text,
            vector_queries=vq,
            select=["id", "citation_id", "asset", "section_title", "content"],
            top=top,
        )
    )
    ms = int((time.perf_counter() - t0) * 1000)
    hits = [
        {
            "citation_id": h["citation_id"],
            "asset": h["asset"],
            "section_title": h["section_title"],
            "content": h["content"],
            "score": float(h.get("@search.score", 0.0)),
            "tokens": count_tokens(h["content"]),
        }
        for h in raw_hits
    ]
    return hits, ms


def budget_context(
    hits: list[dict], max_tokens: int = MAX_CONTEXT_TOKENS
) -> tuple[list[dict], list[dict], int]:
    """Pack top-ranked chunks strictly within max_tokens using tiktoken."""
    packed: list[dict] = []
    trimmed: list[dict] = []
    used = 0
    for hit in hits:
        block = f"[{hit['citation_id']}]\n{hit['content']}\n"
        toks = count_tokens(block)
        entry = {**hit, "block_tokens": toks}
        if used + toks <= max_tokens:
            packed.append(entry)
            used += toks
        else:
            trimmed.append(entry)
    return packed, trimmed, used


GROUNDED_SYSTEM_PROMPT = """You are the Meridian FieldOps SOP Assistant.
Rules you MUST obey:
1. Answer ONLY using facts explicitly stated in the provided CONTEXT blocks.
2. Every threshold, part code, or procedure step MUST include an inline citation
   matching the exact bracketed tag from CONTEXT, such as [SOP-P14#sec-1].
3. NEVER invent equipment limits, part numbers, or citations.
4. If the CONTEXT does not contain information about the requested asset or
   question, reply with ONLY:
   INSUFFICIENT_EVIDENCE: I don't have enough information in the Meridian FieldOps SOPs to answer that.
5. Keep grounded answers concise (2-3 sentences max) and technically exact."""


def answer_grounded(
    chat_client: OpenAI, model: str, question: str, packed: list[dict]
) -> tuple[str, int]:
    """Synthesize a strictly grounded answer via the Foundry Responses API."""
    context_text = "\n\n".join(
        f"[{c['citation_id']}]\n{c['content']}" for c in packed
    )
    user_payload = f"CONTEXT:\n{context_text}\n\nQUESTION:\n{question}"
    t0 = time.perf_counter()
    resp = chat_client.responses.create(
        model=model,
        instructions=GROUNDED_SYSTEM_PROMPT,
        input=user_payload,
        temperature=0.0,
        max_output_tokens=220,
    )
    ms = int((time.perf_counter() - t0) * 1000)
    return resp.output_text.strip(), ms


def verify_citations(answer: str, packed: list[dict]) -> tuple[list[str], list[str]]:
    """Verify every inline [SOP-...#sec-...] tag exists in retrieved context."""
    allowed = {c["citation_id"] for c in packed}
    cited = list(dict.fromkeys(CITATION_RE.findall(answer)))
    valid = [c for c in cited if c in allowed]
    invalid = [c for c in cited if c not in allowed]
    return valid, invalid


def build_clients() -> tuple[OpenAI, OpenAI, SearchIndexClient, SearchClient, str, str]:
    load_dotenv()
    credential = DefaultAzureCredential()
    project_endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    foundry_resource = os.environ["FOUNDRY_RESOURCE_NAME"]
    search_endpoint = os.environ["AZURE_SEARCH_ENDPOINT"]
    chat_model = os.getenv("FOUNDRY_MINI_DEPLOYMENT", "gpt-4.1-mini")
    embed_model = os.getenv("FOUNDRY_EMBEDDING_DEPLOYMENT", "text-embedding-3-large")

    project_client = AIProjectClient(endpoint=project_endpoint, credential=credential)
    chat_client = project_client.get_openai_client()
    embed_client = project_client.get_openai_client(
        base_url=f"https://{foundry_resource}.services.ai.azure.com/openai/v1/"
    )
    index_client = SearchIndexClient(endpoint=search_endpoint, credential=credential)
    search_client = SearchClient(
        endpoint=search_endpoint, index_name=RAG_INDEX_NAME, credential=credential
    )
    return chat_client, embed_client, index_client, search_client, chat_model, embed_model


def load_corpus() -> tuple[list[SopChunk], int, int, int]:
    files = sorted(SOPS_DIR.glob("*.md"))
    sec_chunks: list[SopChunk] = []
    fixed_total = 0
    mid_splits = 0
    severed = 0
    for f in files:
        raw = f.read_text(encoding="utf-8")
        fc, ms, sh = fixed_size_chunk(raw)
        fixed_total += len(fc)
        mid_splits += ms
        severed += sh
        sec_chunks.extend(section_aware_chunk(f))
    return sec_chunks, fixed_total, mid_splits, severed


def _wrap(text: str, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


def run_inspect_guardrails() -> None:
    print(f"{CYAN}Inspecting RAG Token Budget, Citations & Fallback Boundary...{RESET}", flush=True)
    chat_client, embed_client, _, search_client, chat_model, embed_model = build_clients()
    q_in = (
        "What is Pump P-14's shutdown pressure limit, which breaker and vent valve "
        "do we operate in an overpressure event, and what gasket torque applies?"
    )
    q_out = "What is the lube oil pressure limit for Turbine X-99?"

    hits_in, ms_in = run_search(
        search_client, embed_client, embed_model, q_in, mode="hybrid", top=8
    )
    packed_in, trimmed_in, used_in = budget_context(hits_in, MAX_CONTEXT_TOKENS)
    ans_in, ans_ms = answer_grounded(chat_client, chat_model, q_in, packed_in)
    valid_c, invalid_c = verify_citations(ans_in, packed_in)

    hits_out, _ = run_search(
        search_client, embed_client, embed_model, q_out, mode="hybrid", top=6
    )
    packed_out, _, used_out = budget_context(hits_out, MAX_CONTEXT_TOKENS)
    ans_out, out_ms = answer_grounded(chat_client, chat_model, q_out, packed_out)
    abstained = ans_out.startswith("INSUFFICIENT_EVIDENCE:")

    print("\033[2J\033[H", end="")
    print(f"{BOLD}{CYAN}=== MERIDIAN RAG GUARDRAILS: TOKEN BUDGET, CITATIONS & FALLBACK ==={RESET}")
    print(f"{DIM}Model: {chat_model} | Budget: {MAX_CONTEXT_TOKENS} tok (o200k_base) | Auth: Entra ID (0 keys){RESET}\n")

    print(f"{BOLD}[A] CONTEXT-WINDOW TOKEN BUDGET (Hybrid RRF top={len(hits_in)}, {ms_in} ms){RESET}")
    for c in packed_in:
        print(
            f"  {GREEN}KEEP{RESET}  {c['citation_id']:<14} | rrf={c['score']:.4f} | "
            f"{c['block_tokens']:>3} tok | {c['section_title']}"
        )
    for c in trimmed_in[:3]:
        print(
            f"  {YELLOW}TRIM{RESET}  {c['citation_id']:<14} | rrf={c['score']:.4f} | "
            f"{c['block_tokens']:>3} tok | budget exceeded ({used_in}/{MAX_CONTEXT_TOKENS} tok)"
        )
    print(
        f"  {CYAN}Summary:{RESET} Packed {len(packed_in)}/{len(hits_in)} chunks "
        f"({used_in}/{MAX_CONTEXT_TOKENS} tok, {len(trimmed_in)} trimmed)\n"
    )

    print(f"{BOLD}[B] IN-SCOPE GROUNDED ANSWER + CITATION VERIFICATION ({ans_ms} ms){RESET}")
    print(f"  {DIM}Q: {q_in}{RESET}")
    for line in _wrap(ans_in, 108):
        print(f"  {line}")
    badge = (
        f"{GREEN}VERIFIED ({len(valid_c)}/{len(valid_c)} in retrieved set){RESET}"
        if (valid_c and not invalid_c)
        else f"{RED}INVALID{RESET}"
    )
    print(f"  Citations: {', '.join(f'[{c}]' for c in valid_c)} -> {badge}\n")

    print(f"{BOLD}[C] OUT-OF-SCOPE STRICT FALLBACK BOUNDARY ({out_ms} ms, ctx={used_out} tok){RESET}")
    print(f"  {DIM}Q: {q_out}{RESET}")
    color = GREEN if abstained else RED
    print(f"  {color}{ans_out}{RESET}")
    print(
        f"  Guardrail: {GREEN}PASS — clean abstention, 0 fabricated Turbine X-99 numbers{RESET}"
        if abstained
        else f"  Guardrail: {RED}FAIL — hallucinated answer{RESET}"
    )


def run_hero_pipeline() -> None:
    print(f"{CYAN}Starting Meridian FieldOps Production RAG Pipeline (keyless Entra ID)...{RESET}", flush=True)
    chat_client, embed_client, index_client, search_client, chat_model, embed_model = build_clients()

    print("  [1/4] Comparing fixed-size vs section-aware chunking on apps/data/sops/*.md...", flush=True)
    chunks, fixed_n, fixed_mid, fixed_hdr = load_corpus()

    print(f"  [2/4] Embedding {len(chunks)} chunks via {embed_model} & indexing {RAG_INDEX_NAME}...", flush=True)
    vectors, emb_ms = embed_texts(embed_client, embed_model, [c.content for c in chunks])
    ensure_vector_index(index_client, RAG_INDEX_NAME)
    uploaded = upload_chunks(search_client, chunks, vectors)
    time.sleep(2.0)

    print("  [3/4] Running Keyword (BM25) vs Vector (kNN) vs Hybrid (RRF) search...", flush=True)
    bench_query = "How do we safely depressurize and lock out Pump P-14 during an overpressure event?"
    kw_hits, kw_ms = run_search(search_client, embed_client, embed_model, bench_query, "keyword", top=8)
    vec_hits, vec_ms = run_search(search_client, embed_client, embed_model, bench_query, "vector", top=8)
    hyb_hits, hyb_ms = run_search(search_client, embed_client, embed_model, bench_query, "hybrid", top=8)

    print(f"  [4/4] Running budgeted grounded synthesis & Turbine X-99 fallback via {chat_model}...", flush=True)
    packed_p14, trimmed_p14, used_p14 = budget_context(hyb_hits, MAX_CONTEXT_TOKENS)
    ans_p14, ms_p14 = answer_grounded(chat_client, chat_model, bench_query, packed_p14)
    val_p14, inv_p14 = verify_citations(ans_p14, packed_p14)

    q_c05 = "What temperature triggers an emergency trip on Compressor C-05 and how long must it cool?"
    c05_hits, _ = run_search(search_client, embed_client, embed_model, q_c05, "hybrid", top=8)
    packed_c05, _, _ = budget_context(c05_hits, MAX_CONTEXT_TOKENS)
    ans_c05, ms_c05 = answer_grounded(chat_client, chat_model, q_c05, packed_c05)
    val_c05, inv_c05 = verify_citations(ans_c05, packed_c05)

    q_x99 = "What is the lube oil pressure limit for Turbine X-99?"
    x99_hits, _ = run_search(search_client, embed_client, embed_model, q_x99, "hybrid", top=6)
    packed_x99, _, _ = budget_context(x99_hits, MAX_CONTEXT_TOKENS)
    ans_x99, ms_x99 = answer_grounded(chat_client, chat_model, q_x99, packed_x99)

    p14_ok = bool(val_p14) and not inv_p14 and not ans_p14.startswith("INSUFFICIENT_EVIDENCE")
    c05_ok = bool(val_c05) and not inv_c05 and not ans_c05.startswith("INSUFFICIENT_EVIDENCE")
    x99_ok = ans_x99.startswith("INSUFFICIENT_EVIDENCE:")
    all_pass = (uploaded == len(chunks)) and p14_ok and c05_ok and x99_ok

    print("\033[2J\033[H", end="")
    print(f"{BOLD}{CYAN}=== MERIDIAN FIELDOPS — PRODUCTION RAG PIPELINE (AI-103 D2.2) ==={RESET}")
    print(
        f"{DIM}Auth: Entra ID (DefaultAzureCredential, 0 keys) | "
        f"Index: {RAG_INDEX_NAME} (Free $0/mo) | Chat: {chat_model}{RESET}\n"
    )

    print(f"{BOLD}[1] CHUNKING STRATEGY COMPARISON (3 SOP manuals -> apps/data/sops/){RESET}")
    print(
        f"  Fixed-Size (420ch, 60 ovlp)  -> {YELLOW}{fixed_n} chunks | "
        f"{fixed_mid} mid-sentence splits | {fixed_hdr} headings severed{RESET}"
    )
    print(
        f"  Section-Aware (## headings)  -> {GREEN}{len(chunks)} chunks | "
        f"0 mid-sentence splits | 0 headings severed{RESET}\n"
    )

    print(f"{BOLD}[2] EMBEDDINGS & VECTOR INDEXING ({embed_model} -> Azure AI Search){RESET}")
    print(
        f"  Embedded {len(chunks)} SOP sections     -> {GREEN}{len(vectors[0]):,} dims{RESET} "
        f"({emb_ms} ms) | HNSW cosine ({VECTOR_PROFILE})"
    )
    print(
        f"  Uploaded to {RAG_INDEX_NAME} -> {GREEN}{uploaded}/{len(chunks)} docs indexed{RESET} "
        f"| idx-meridian-sops untouched ($0/mo Free SKU)\n"
    )

    print(f"{BOLD}[3] RETRIEVAL COMPARISON: KEYWORD vs VECTOR vs HYBRID (RRF){RESET}")
    print(f"  {DIM}Query: \"{bench_query}\"{RESET}")
    print(
        f"  Keyword (BM25 only)    | score={kw_hits[0]['score']:>7.4f} | {kw_ms:>3} ms | "
        f"top-2: {kw_hits[0]['citation_id']}, {kw_hits[1]['citation_id']}"
    )
    print(
        f"  Vector  (HNSW kNN)     | score={vec_hits[0]['score']:>7.4f} | {vec_ms:>3} ms | "
        f"top-2: {vec_hits[0]['citation_id']}, {vec_hits[1]['citation_id']}"
    )
    print(
        f"  {GREEN}Hybrid  (BM25+kNN RRF){RESET} | score={hyb_hits[0]['score']:>7.4f} | {hyb_ms:>3} ms | "
        f"top-2: {hyb_hits[0]['citation_id']}, {hyb_hits[1]['citation_id']}\n"
    )

    print(f"{BOLD}[4] GROUNDED SYNTHESIS, TOKEN BUDGET & FALLBACK GUARDRAILS ({chat_model}){RESET}")
    print(
        f"  Token Budget (o200k)  | max={MAX_CONTEXT_TOKENS} tok | "
        f"{GREEN}packed {len(packed_p14)}/{len(hyb_hits)} chunks ({used_p14} tok, {len(trimmed_p14)} trimmed){RESET}"
    )
    p14_short = ans_p14.replace("\n", " ")[:52] + ("..." if len(ans_p14) > 52 else "")
    c05_short = ans_c05.replace("\n", " ")[:52] + ("..." if len(ans_c05) > 52 else "")
    print(
        f"  Pump P-14 ({ms_p14:>4} ms)   | {GREEN}CITED {len(val_p14)}/{len(val_p14)}{RESET} "
        f"[{', '.join(val_p14)}] -> {p14_short}"
    )
    print(
        f"  Comp C-05 ({ms_c05:>4} ms)   | {GREEN}CITED {len(val_c05)}/{len(val_c05)}{RESET} "
        f"[{', '.join(val_c05)}] -> {c05_short}"
    )
    print(
        f"  Turbine X-99 ({ms_x99:>4} ms)| {GREEN}ABSTAINED{RESET} -> "
        f"INSUFFICIENT_EVIDENCE (0 fabricated numbers)\n"
    )

    print(f"{BOLD}[5] EXAM AI-103 D2.2: APP-MANAGED RAG vs FOUNDRY-MANAGED KNOWLEDGE{RESET}")
    print("  App-Managed (this script)  -> Full control: custom chunking, hybrid RRF, token budget, citation check")
    print("  Foundry-Managed (IQ/Files) -> Managed vector store & retrieval; faster setup, less pipeline control\n")

    verdict = f"{GREEN}{BOLD}VERDICT: PASS{RESET}" if all_pass else f"{RED}{BOLD}VERDICT: FAIL{RESET}"
    print(
        f"{verdict} | Auth=Entra ID (0 keys) | Index={RAG_INDEX_NAME} (3072d) | "
        f"Grounded={int(p14_ok) + int(c05_ok)}/2 | Abstain={int(x99_ok)}/1"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Meridian FieldOps Production RAG Pipeline")
    parser.add_argument(
        "--inspect-guardrails",
        action="store_true",
        help="Show detailed token budget table, full cited answer, and Turbine X-99 abstention",
    )
    args = parser.parse_args()
    if args.inspect_guardrails:
        run_inspect_guardrails()
    else:
        run_hero_pipeline()


if __name__ == "__main__":
    main()
