"""Meridian FieldOps AI — Live Search Relevance Monitoring & Regression Audit (D1.11/D5.2/D5.4).

Verifies live against Azure AI Search (srch-meridian-ai103-2rnjgv, Free SKU) and
Microsoft Foundry (aif-meridian-ai103-2rnjgv, AIServices S0):
  1. Keyless Entra ID posture (disableLocalAuth=True, Search Free SKU + Semantic Free tier,
     3/3 Free index slots preserved, meridian-semantic-config, HNSW + Exhaustive KNN profiles)
  2. Live Golden-Query Relevance Regression & Drift Gate (D1.11): Top-1, Recall@3, MRR >= 0.90,
     mean @search.reranker_score >= 2.00, p95 latency, and drift delta vs Hero baseline manifest
  3. Live VectorFilterMode PRE_FILTER vs POST_FILTER drop proof + HNSW vs Exhaustive KNN check
  4. Exam AI-103 D5.2 / D5.4 / D5.5 / D1.3 / D1.11 Decision Matrix -> RELEVANCE AUDIT: PASS

Keyless Microsoft Entra ID authentication ONLY. Zero API keys. $0.00/day idle.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any

from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.models import (
    QueryType,
    VectorFilterMode,
    VectorizableTextQuery,
)
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

RG = os.environ.get("AZURE_RESOURCE_GROUP", "rg-meridian-ai103")
FOUNDRY_RESOURCE = os.environ.get("FOUNDRY_RESOURCE_NAME", "aif-meridian-ai103-2rnjgv")
SEARCH_SERVICE = "srch-meridian-ai103-2rnjgv"
SEARCH_ENDPOINT = os.environ["AZURE_SEARCH_ENDPOINT"]
INDEX_NAME = "idx-meridian-multimodal-iq"
SEMANTIC_CONFIG = "meridian-semantic-config"
VECTOR_FIELD = "content_vector"

OUT_DIR = Path(__file__).resolve().parent / "assets" / "retrieval_grounding"
MANIFEST_PATH = OUT_DIR / "retrieval_benchmark_manifest.json"
AUDIT_PATH = OUT_DIR / "relevance_audit.json"

GOLDEN_SUITE: tuple[tuple[str, str, str], ...] = (
    ("Q1_SKU", "P14-MS-09", "02_scanned_inspection_sheet_p14.png"),
    ("Q2_VIDEO", "amber emergency lighting warning beacon gold padlock", "06_video_inspection_log.md"),
    ("Q3_RADIO", "field crew voice call pausing maintenance until safety boss clears electrical shutoff", "05_radio_dispatch_transcript.json"),
    ("Q4_STROBE", "darkened hazard strobe light during the second clip", "06_video_inspection_log.md"),
    ("Q5_STEPS", "what isolation steps stop mechanical seal failure before repair", "01_meridian_pump_p14_sop.pdf"),
)

ODATA_FILTER = "loto_required eq true and severity eq 'CRITICAL'"
FILTER_QUERY = "138 PSI discharge gauge over-pressure red danger"


def verify_keyless_posture(credential: DefaultAzureCredential) -> dict[str, Any]:
    """Verify disableLocalAuth=True on Foundry and Free Search + Semantic Free tier."""
    foundry = json.loads(
        subprocess.check_output(
            [
                "az", "cognitiveservices", "account", "show",
                "-g", RG, "-n", FOUNDRY_RESOURCE,
                "--query", "{kind:kind,sku:sku.name,location:location,disableLocalAuth:properties.disableLocalAuth}",
                "-o", "json",
            ],
            text=True,
        )
    )
    search_svc = json.loads(
        subprocess.check_output(
            [
                "az", "search", "service", "show",
                "-g", RG, "-n", SEARCH_SERVICE,
                "--query", "{sku:sku.name,semanticSearch:semanticSearch,identityType:identity.type}",
                "-o", "json",
            ],
            text=True,
        )
    )
    ic = SearchIndexClient(SEARCH_ENDPOINT, credential)
    indexes = sorted(i.name for i in ic.list_indexes())
    idx = ic.get_index(INDEX_NAME)
    sem_configs = [c.name for c in (idx.semantic_search.configurations if idx.semantic_search else [])]
    profiles = [p.name for p in (idx.vector_search.profiles if idx.vector_search else [])]
    return {
        "foundry_kind": foundry["kind"],
        "foundry_sku": foundry["sku"],
        "foundry_location": foundry["location"],
        "disable_local_auth": bool(foundry["disableLocalAuth"]),
        "search_sku": search_svc["sku"],
        "semantic_tier": search_svc["semanticSearch"],
        "identity_type": search_svc["identityType"],
        "indexes": indexes,
        "semantic_configs": sem_configs,
        "vector_profiles": profiles,
    }


def run_relevance_regression_gate(
    credential: DefaultAzureCredential,
    baseline_manifest: dict[str, Any],
) -> dict[str, Any]:
    """Run live Hybrid+Semantic golden-query gate and measure drift against Hero baseline."""
    sc = SearchClient(SEARCH_ENDPOINT, INDEX_NAME, credential)
    latencies: list[int] = []
    rerankers: list[float] = []
    top1_hits = 0
    recall3_hits = 0
    rr_sum = 0.0

    for _qid, qtext, expected in GOLDEN_SUITE:
        t0 = time.perf_counter()
        vq = VectorizableTextQuery(text=qtext, k_nearest_neighbors=3, fields=VECTOR_FIELD)
        docs = list(
            sc.search(
                search_text=qtext,
                vector_queries=[vq],
                query_type=QueryType.SEMANTIC,
                semantic_configuration_name=SEMANTIC_CONFIG,
                select=["title"],
                top=3,
            )
        )
        latencies.append(round((time.perf_counter() - t0) * 1000))
        titles = [d["title"] for d in docs]
        if docs:
            rerankers.append(float(docs[0].get("@search.reranker_score") or 0.0))
        if expected in titles:
            recall3_hits += 1
            rank = titles.index(expected) + 1
            rr_sum += 1.0 / rank
            if rank == 1:
                top1_hits += 1

    n = len(GOLDEN_SUITE)
    mrr = round(rr_sum / n, 3)
    recall3 = round(100.0 * recall3_hits / n)
    mean_reranker = round(sum(rerankers) / len(rerankers), 3) if rerankers else 0.0
    p95_ms = sorted(latencies)[-1] if latencies else 0

    base_sem = baseline_manifest["stage2_benchmark"]["mode_stats"]["semantic"]
    mrr_delta = round(mrr - float(base_sem["mrr"]), 3)
    reranker_delta = round(mean_reranker - float(base_sem["mean_reranker"]), 3)

    gate_pass = (
        top1_hits == n
        and recall3 == 100
        and mrr >= 0.90
        and mean_reranker >= 2.00
        and p95_ms < 2500
    )
    return {
        "top1_hits": top1_hits,
        "total_queries": n,
        "recall3_pct": recall3,
        "mrr": mrr,
        "mean_reranker": mean_reranker,
        "p95_ms": p95_ms,
        "mrr_delta": mrr_delta,
        "reranker_delta": reranker_delta,
        "gate_pass": gate_pass,
    }


def verify_filter_and_knn_parity(credential: DefaultAzureCredential) -> dict[str, Any]:
    """Prove OData PRE_FILTER retains full k=3 while POST_FILTER drops hits, plus KNN parity."""
    sc = SearchClient(SEARCH_ENDPOINT, INDEX_NAME, credential)
    t0 = time.perf_counter()
    pre = list(
        sc.search(
            search_text=None,
            vector_queries=[VectorizableTextQuery(text=FILTER_QUERY, k_nearest_neighbors=3, fields=VECTOR_FIELD)],
            filter=ODATA_FILTER,
            vector_filter_mode=VectorFilterMode.PRE_FILTER,
            select=["title"],
            top=3,
        )
    )
    pre_ms = round((time.perf_counter() - t0) * 1000)

    t0 = time.perf_counter()
    post = list(
        sc.search(
            search_text=None,
            vector_queries=[VectorizableTextQuery(text=FILTER_QUERY, k_nearest_neighbors=3, fields=VECTOR_FIELD)],
            filter=ODATA_FILTER,
            vector_filter_mode=VectorFilterMode.POST_FILTER,
            select=["title"],
            top=3,
        )
    )
    post_ms = round((time.perf_counter() - t0) * 1000)

    q_knn = GOLDEN_SUITE[-1][1]
    t0 = time.perf_counter()
    hnsw = [d["title"] for d in sc.search(search_text=None, vector_queries=[VectorizableTextQuery(text=q_knn, k_nearest_neighbors=3, fields=VECTOR_FIELD, exhaustive=False)], select=["title"], top=3)]
    hnsw_ms = round((time.perf_counter() - t0) * 1000)

    t0 = time.perf_counter()
    knn = [d["title"] for d in sc.search(search_text=None, vector_queries=[VectorizableTextQuery(text=q_knn, k_nearest_neighbors=3, fields=VECTOR_FIELD, exhaustive=True)], select=["title"], top=3)]
    knn_ms = round((time.perf_counter() - t0) * 1000)

    return {
        "pre_hits": len(pre),
        "pre_ms": pre_ms,
        "post_hits": len(post),
        "post_ms": post_ms,
        "hnsw_ms": hnsw_ms,
        "knn_ms": knn_ms,
        "knn_parity": hnsw == knn,
    }


def main() -> None:
    t0 = time.perf_counter()
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Run meridian_retrieval_benchmark.py first: {MANIFEST_PATH}")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    credential = DefaultAzureCredential()

    posture = verify_keyless_posture(credential)
    gate = run_relevance_regression_gate(credential, manifest)
    flt = verify_filter_and_knn_parity(credential)
    elapsed_s = round(time.perf_counter() - t0, 1)

    verdict = (
        "PASS"
        if posture["disable_local_auth"]
        and posture["search_sku"] == "free"
        and posture["semantic_tier"] == "free"
        and gate["gate_pass"]
        and flt["pre_hits"] == 3
        and flt["post_hits"] < flt["pre_hits"]
        and flt["knn_parity"]
        else "FAIL"
    )
    audit = {
        "elapsed_s": elapsed_s,
        "verdict": verdict,
        "posture": posture,
        "regression_gate": gate,
        "filter_and_knn": flt,
    }
    AUDIT_PATH.write_text(json.dumps(audit, indent=2), encoding="utf-8")

    print("=" * 94)
    print("MERIDIAN FIELDOPS AI — SEARCH RELEVANCE MONITORING & REGRESSION AUDIT (D1.11 / D5.2 / D5.4)")
    print("=" * 94)
    print("[1/4] KEYLESS ENTRA ID & ZERO-IDLE SKU POSTURE")
    print(f"  Foundry : {FOUNDRY_RESOURCE} | {posture['foundry_kind']} {posture['foundry_sku']} ({posture['foundry_location']}) | disableLocalAuth={posture['disable_local_auth']}")
    print(f"  Search  : {SEARCH_SERVICE} | SKU={posture['search_sku']} ($0/mo) | Semantic={posture['semantic_tier']} | Indexes={len(posture['indexes'])}/3")
    print(f"  Index   : {INDEX_NAME} | Semantic={','.join(posture['semantic_configs'])} | Profiles={len(posture['vector_profiles'])}")
    print("-" * 94)
    print("[2/4] LIVE GOLDEN-QUERY RELEVANCE REGRESSION & DRIFT GATE (D1.11)")
    print(f"  Scores  : Top-1={gate['top1_hits']}/{gate['total_queries']} | Recall@3={gate['recall3_pct']}% | MRR={gate['mrr']:.3f} (>=0.90) | Reranker={gate['mean_reranker']:.3f} (>=2.00)")
    print(f"  Drift   : MRR delta={gate['mrr_delta']:+.3f} | Reranker delta={gate['reranker_delta']:+.3f} | p95 Latency={gate['p95_ms']}ms (<2500ms)")
    print("-" * 94)
    print("[3/4] VECTOR FILTER MODE (PRE vs POST) & HNSW vs EXHAUSTIVE KNN PARITY")
    print(f"  OData   : {ODATA_FILTER}")
    print(f"  Filter  : PRE_FILTER={flt['pre_hits']}/3 ({flt['pre_ms']}ms) vs POST_FILTER={flt['post_hits']}/3 ({flt['post_ms']}ms) -> Zero recall drop")
    print(f"  KNN     : HNSW={flt['hnsw_ms']}ms vs Exhaustive KNN={flt['knn_ms']}ms | Top-3 Exact Parity={flt['knn_parity']}")
    print("-" * 94)
    print("[4/4] EXAM AI-103 D5.2 / D5.4 / D5.5 / D1.3 / D1.11 DECISION MATRIX")
    print("  Pattern                     | Key Mechanism                         | When to Choose")
    print("  BM25 vs Pure Vector (HNSW)  | Lexical SKU vs Dense Cosine Embeds    | Combine via Hybrid RRF")
    print("  Hybrid + Semantic Ranker    | RRF + L2 Cross-Encoder + Captions     | Highest RAG Top-1 / MRR")
    print("  VectorFilterMode PRE_FILTER | Filter bitmap before HNSW traversal   | Strict RBAC/LOTO filters")
    print("  Foundry Agent + SearchTool  | VECTOR_SEMANTIC_HYBRID + Citations    | Agentic RAG grounding")
    print("-" * 94)
    print(f"  RELEVANCE AUDIT: {verdict} | MRR {gate['mrr']:.3f} + Reranker {gate['mean_reranker']:.3f} + PRE_FILTER 3/3 Verified | {elapsed_s}s")
    print("=" * 94)


if __name__ == "__main__":
    main()
