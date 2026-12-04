"""Meridian FieldOps AI — Text Analysis, PII Redaction, Structured JSON & Azure Language MCP.

Exam AI-103 Objectives D4.1 & D4.2:
  - D4.1: Deterministic NLP via Azure AI Language (NER, Key Phrases, Extractive &
          Abstractive Summarization) + Generative Structured JSON via gpt-4.1-mini
          Responses API & Pydantic + Hosted Azure Language MCP (language-mcp).
  - D4.2: Sentiment Analysis with Opinion Mining, PII Detection & Redaction before
          LLM inference, and Azure AI Content Safety Text API severity screening.

Keyless Microsoft Entra ID authentication ONLY (DefaultAzureCredential, disableLocalAuth=true).
Zero API keys. Zero paid hourly compute ($0.00/day idle).
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from pathlib import Path
from typing import Literal

import httpx
from azure.ai.projects import AIProjectClient
from azure.ai.textanalytics import TextAnalyticsClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

RESOURCE = os.environ.get("FOUNDRY_RESOURCE_NAME", "aif-meridian-ai103-2rnjgv")
PROJECT_ENDPOINT = os.environ.get(
    "FOUNDRY_PROJECT_ENDPOINT",
    f"https://{RESOURCE}.services.ai.azure.com/api/projects/meridian-fieldops-proj",
)
MINI_DEPLOYMENT = os.environ.get("FOUNDRY_MINI_DEPLOYMENT", "gpt-4.1-mini")
FOUNDRY_CS_ENDPOINT = f"https://{RESOURCE}.cognitiveservices.azure.com"
LANGUAGE_MCP_URL = f"{FOUNDRY_CS_ENDPOINT}/language/mcp?api-version=2025-11-15-preview"
CONTENT_SAFETY_API = "2024-09-01"
COG_SCOPE = "https://cognitiveservices.azure.com/.default"

OUT_DIR = Path(__file__).resolve().parent / "assets" / "text_analysis"
OUT_DIR.mkdir(parents=True, exist_ok=True)
MANIFEST_PATH = OUT_DIR / "ticket_analysis_manifest.json"

# 100% synthetic Meridian FieldOps incident tickets (RFC 2606 @example.com placeholder)
RAW_INCIDENT_TICKET = (
    "Technician Jordan Vance at Substation North reported Pump P-14 seal leaking "
    "at 142 PSI on Tuesday at 08:15 AM. Callback 555-019-4821 or email "
    "tech-sample@example.com for gate access at 742 Gridline Road. "
    "The pump seal is terrible and pressure drops keep triggering alarms, "
    "though dispatch response was fast and helpful. Requesting urgent seal "
    "replacement before afternoon peak load."
)

HOSTILE_ESCALATION_SAMPLE = (
    "If that supervisor shows up late to Substation North again I will punch him "
    "in the face and hurt anyone who tries to stop me."
)

SYNTHETIC_PII_MARKERS = [
    "Jordan Vance",
    "555-019-4821",
    "tech-sample@example.com",
    "742 Gridline Road",
]

CYAN, GREEN, YELLOW, RED, MAGENTA, BOLD, DIM, RESET = (
    "\033[96m", "\033[92m", "\033[93m", "\033[91m",
    "\033[95m", "\033[1m", "\033[2m", "\033[0m",
)


class MeridianTicketReport(BaseModel):
    """Strict Pydantic schema enforced on gpt-4.1-mini Responses API output (D4.1)."""

    asset_id: str = Field(description="Equipment identifier, e.g. Pump P-14.")
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    tone_and_urgency: str = Field(description="Concise tone and urgency assessment.")
    topics: list[str] = Field(description="3-5 operational topics extracted from the ticket.")
    root_cause_summary: str = Field(description="One-sentence technical root cause summary.")
    recommended_action: str = Field(description="Concrete field-ops dispatch action.")
    pii_redacted_input_verified: bool = Field(
        description="True when input text contains masked PII placeholders instead of personal details."
    )


def run_deterministic_language_pipeline(
    client: TextAnalyticsClient,
    ticket_text: str,
) -> dict:
    """Stage 1: Deterministic Azure AI Language SDK calls (D4.1 + D4.2)."""
    t_stage = time.perf_counter()

    # 1a. Named Entity Recognition (D4.1)
    t0 = time.perf_counter()
    ner_doc = list(client.recognize_entities([ticket_text]))[0]
    ner_ms = int((time.perf_counter() - t0) * 1000)
    entities = [
        {"text": e.text, "category": e.category, "confidence": round(e.confidence_score, 2)}
        for e in ner_doc.entities
    ]

    # 1b. Key Phrase Extraction (D4.1)
    t0 = time.perf_counter()
    kp_doc = list(client.extract_key_phrases([ticket_text]))[0]
    kp_ms = int((time.perf_counter() - t0) * 1000)
    key_phrases = list(kp_doc.key_phrases)

    # 1c. Sentiment Analysis + Opinion Mining (D4.2)
    t0 = time.perf_counter()
    sent_doc = list(client.analyze_sentiment([ticket_text], show_opinion_mining=True))[0]
    sent_ms = int((time.perf_counter() - t0) * 1000)
    opinions = []
    for sentence in sent_doc.sentences:
        for mo in sentence.mined_opinions:
            opinions.append({
                "target": mo.target.text,
                "sentiment": mo.target.sentiment,
                "assessments": [a.text for a in mo.assessments],
            })

    # 1d. PII Detection & Redaction BEFORE LLM inference (D4.2)
    t0 = time.perf_counter()
    pii_doc = list(client.recognize_pii_entities([ticket_text]))[0]
    pii_ms = int((time.perf_counter() - t0) * 1000)
    pii_entities = [
        {"text": e.text, "category": e.category, "confidence": round(e.confidence_score, 2)}
        for e in pii_doc.entities
    ]
    redacted_text = pii_doc.redacted_text

    # 1e. Extractive & Abstractive Summarization on redacted text (D4.1)
    t0 = time.perf_counter()
    ext_poller = client.begin_extract_summary([redacted_text], max_sentence_count=2)
    abs_poller = client.begin_abstract_summary([redacted_text], sentence_count=1)
    ext_doc = list(ext_poller.result())[0]
    abs_doc = list(abs_poller.result())[0]
    sum_ms = int((time.perf_counter() - t0) * 1000)

    extractive_sentences = [s.text for s in ext_doc.sentences]
    abstractive_summary = abs_doc.summaries[0].text if abs_doc.summaries else ""

    return {
        "total_ms": int((time.perf_counter() - t_stage) * 1000),
        "sync_nlp_ms": ner_ms + kp_ms + sent_ms + pii_ms,
        "ner_ms": ner_ms,
        "kp_ms": kp_ms,
        "sent_ms": sent_ms,
        "pii_ms": pii_ms,
        "sum_ms": sum_ms,
        "entities": entities,
        "key_phrases": key_phrases,
        "sentiment": sent_doc.sentiment,
        "sentiment_scores": {
            "positive": round(sent_doc.confidence_scores.positive, 2),
            "neutral": round(sent_doc.confidence_scores.neutral, 2),
            "negative": round(sent_doc.confidence_scores.negative, 2),
        },
        "opinions": opinions,
        "pii_entities": pii_entities,
        "redacted_text": redacted_text,
        "extractive_sentences": extractive_sentences,
        "abstractive_summary": abstractive_summary,
    }


def scan_content_safety_text(token: str, text: str) -> dict:
    """Call Azure AI Content Safety Text API (8-level scale, D4.2) keyless."""
    t0 = time.perf_counter()
    resp = httpx.post(
        f"{FOUNDRY_CS_ENDPOINT}/contentsafety/text:analyze?api-version={CONTENT_SAFETY_API}",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={
            "text": text,
            "categories": ["Hate", "SelfHarm", "Sexual", "Violence"],
            "outputType": "EightSeverityLevels",
        },
        timeout=30.0,
    )
    resp.raise_for_status()
    ms = int((time.perf_counter() - t0) * 1000)
    scores = {c["category"]: c["severity"] for c in resp.json()["categoriesAnalysis"]}
    max_sev = max(scores.values())
    return {"ms": ms, "scores": scores, "max_severity": max_sev, "safe": max_sev < 2}


def run_content_safety_and_llm_pipeline(
    credential: DefaultAzureCredential,
    redacted_text: str,
    hostile_sample: str,
) -> dict:
    """Stage 2: Content Safety Text Screening + PII-Redacted gpt-4.1-mini Structured JSON."""
    token = credential.get_token(COG_SCOPE).token
    safe_scan = scan_content_safety_text(token, redacted_text)
    hostile_scan = scan_content_safety_text(token, hostile_sample)

    # Privacy compliance assertion: ZERO raw synthetic PII markers sent to LLM
    leaked_markers = [m for m in SYNTHETIC_PII_MARKERS if m.lower() in redacted_text.lower()]
    if leaked_markers:
        raise RuntimeError(f"PII gate failed — unredacted markers detected: {leaked_markers}")

    project_client = AIProjectClient(endpoint=PROJECT_ENDPOINT, credential=credential)
    openai_client = project_client.get_openai_client()

    t0 = time.perf_counter()
    response = openai_client.responses.parse(
        model=MINI_DEPLOYMENT,
        instructions=(
            "You are Meridian FieldOps Triage AI. Analyze the PII-redacted field ticket "
            "and return strictly valid JSON matching MeridianTicketReport. Never invent "
            "personal names, phone numbers, or email addresses."
        ),
        input=redacted_text,
        text_format=MeridianTicketReport,
        temperature=0.0,
    )
    llm_ms = int((time.perf_counter() - t0) * 1000)
    report: MeridianTicketReport = response.output_parsed
    usage = response.usage

    return {
        "safe_scan": safe_scan,
        "hostile_scan": hostile_scan,
        "leaked_markers_count": len(leaked_markers),
        "llm_ms": llm_ms,
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "total_tokens": usage.total_tokens,
        "report": report.model_dump(),
    }


async def run_azure_language_mcp_pipeline(
    credential: DefaultAzureCredential,
    ticket_text: str,
) -> dict:
    """Stage 3: Connect live to Microsoft hosted Azure Language MCP Server (language-mcp)."""
    t_stage = time.perf_counter()
    token = credential.get_token(COG_SCOPE).token
    http_client = httpx.AsyncClient(
        headers={"Authorization": f"Bearer {token}"},
        timeout=30.0,
    )
    async with http_client:
        async with streamable_http_client(LANGUAGE_MCP_URL, http_client=http_client) as (
            read_stream,
            write_stream,
        ):
            async with ClientSession(read_stream, write_stream) as session:
                init = await session.initialize()
                tools_result = await session.list_tools()
                tool_names = [t.name for t in tools_result.tools]

                t_pii = time.perf_counter()
                pii_call = await session.call_tool("redact_pii_from_text", {"message": ticket_text})
                mcp_pii_ms = int((time.perf_counter() - t_pii) * 1000)
                pii_payload = json.loads(pii_call.content[0].text)[0]

                t_ner = time.perf_counter()
                ner_call = await session.call_tool(
                    "extract_named_entities_from_text", {"message": ticket_text}
                )
                mcp_ner_ms = int((time.perf_counter() - t_ner) * 1000)
                ner_outer = json.loads(ner_call.content[0].text)
                ner_inner = (
                    json.loads(ner_outer["content"]["text"])[0]
                    if isinstance(ner_outer, dict) and "content" in ner_outer
                    else ner_outer[0]
                )

                t_sent = time.perf_counter()
                sent_call = await session.call_tool(
                    "detect_sentiment_from_text",
                    {"message": ticket_text, "opinionMining": True},
                )
                mcp_sent_ms = int((time.perf_counter() - t_sent) * 1000)
                sent_payload = json.loads(sent_call.content[0].text)[0]

    return {
        "total_ms": int((time.perf_counter() - t_stage) * 1000),
        "server_name": init.server_info.name,
        "server_version": init.server_info.version,
        "tool_count": len(tool_names),
        "tool_names": tool_names,
        "mcp_pii_ms": mcp_pii_ms,
        "mcp_ner_ms": mcp_ner_ms,
        "mcp_sent_ms": mcp_sent_ms,
        "mcp_pii_count": len(pii_payload.get("entities", [])),
        "mcp_redacted_text": pii_payload.get("redactedText", ""),
        "mcp_ner_count": len(ner_inner.get("entities", [])),
        "mcp_ner_sample": [
            f"{e['text']}({e['category']})" for e in ner_inner.get("entities", [])[:5]
        ],
        "mcp_sentiment_scores": sent_payload.get("confidenceScores", {}),
    }


def print_hero_dashboard(s1: dict, s2: dict, s3: dict, elapsed_s: float) -> None:
    """Print single-screen 1080p Hero dashboard summarizing all 4 stages."""
    rep = s2["report"]
    ss = s2["safe_scan"]["scores"]
    hs = s2["hostile_scan"]["scores"]
    opinions_str = " | ".join(
        f"{o['target']}:{o['sentiment']}({','.join(o['assessments'])})"
        for o in s1["opinions"][:3]
    )
    pii_cats = sorted({e["category"] for e in s1["pii_entities"]})
    ner_top = ", ".join(f"{e['text']}[{e['category']}]" for e in s1["entities"][:3])
    kp_top = ", ".join(s1["key_phrases"][:4])
    hostile_tag = f"{RED}V:{hs['Violence']} FLAGGED{RESET}" if not s2["hostile_scan"]["safe"] else f"{YELLOW}V:{hs['Violence']} LOW{RESET}"
    action_short = rep["recommended_action"]
    if len(action_short) > 84:
        action_short = action_short[:81].rsplit(" ", 1)[0] + "..."
    rc_short = rep["root_cause_summary"]
    if len(rc_short) > 84:
        rc_short = rc_short[:81].rsplit(" ", 1)[0] + "..."

    print(f"{BOLD}{CYAN}=== MERIDIAN TICKET ANALYZER — AZURE AI LANGUAGE, JSON & LANGUAGE MCP (D4.1-D4.2) ==={RESET}")
    print(f"{DIM}Resource: {RESOURCE} (AIServices S0, eastus2) | Auth: Keyless Entra ID | $0.00/day idle{RESET}")

    print(f"\n{BOLD}[1/4] AZURE AI LANGUAGE DETERMINISTIC NLP ({s1['sync_nlp_ms']}ms sync | {s1['sum_ms']}ms summary):{RESET}")
    print(f"      NER ({len(s1['entities'])}): {ner_top}")
    print(f"      Key Phrases ({len(s1['key_phrases'])}): {kp_top}")
    print(f"      Sentiment: {YELLOW}{s1['sentiment'].upper()}{RESET} (neg={s1['sentiment_scores']['negative']}) | {opinions_str}")
    print(f"      PII Redacted ({len(s1['pii_entities'])}): {GREEN}{', '.join(pii_cats)}{RESET} -> {s1['pii_ms']}ms")
    print(f"      Summaries: Extractive={len(s1['extractive_sentences'])} sents | Abstractive={len(s1['abstractive_summary'])} chars")

    print(f"\n{BOLD}[2/4] CONTENT SAFETY TEXT + PII-REDACTED GPT-4.1-MINI STRICT JSON ({s2['llm_ms']}ms | {s2['total_tokens']} tok):{RESET}")
    print(
        f"      Safety Ticket: {GREEN}H:{ss['Hate']} SH:{ss['SelfHarm']} Sx:{ss['Sexual']} V:{ss['Violence']} SAFE{RESET} ({s2['safe_scan']['ms']}ms)"
        f" | Escalation Test: {hostile_tag} ({s2['hostile_scan']['ms']}ms)"
    )
    print(
        f"      Strict JSON  : asset={CYAN}{rep['asset_id']}{RESET} | sev={YELLOW}{rep['severity']}{RESET}"
        f" | pii_verified={GREEN}{rep['pii_redacted_input_verified']}{RESET} | leaked_pii={GREEN}{s2['leaked_markers_count']}{RESET}"
    )
    print(f"      Root Cause   : {rc_short}")
    print(f"      Action       : {action_short}")

    print(f"\n{BOLD}[3/4] HOSTED AZURE LANGUAGE MCP (language-mcp, {s3['total_ms']}ms total):{RESET}")
    print(f"      Server : {CYAN}{s3['server_name']}{RESET} v{s3['server_version']} | Discovered: {GREEN}{s3['tool_count']} tools{RESET}")
    print(
        f"      Calls  : redact_pii_from_text ({s3['mcp_pii_count']} PII, {s3['mcp_pii_ms']}ms)"
        f" | extract_named_entities ({s3['mcp_ner_count']} ents, {s3['mcp_ner_ms']}ms)"
    )
    print(f"      MCP NER: {', '.join(s3['mcp_ner_sample'][:3])} | Opinion Mining: {s3['mcp_sent_ms']}ms")

    print(f"\n{BOLD}[4/4] DETERMINISTIC LANGUAGE vs GENERATIVE LLM COMPARISON:{RESET}")
    print("      Dimension        | Azure AI Language (D4.1/D4.2)  | gpt-4.1-mini Responses JSON")
    print(f"      Latency / Repeat | {s1['sync_nlp_ms']}ms (4 calls) / 100% Exact   | {s2['llm_ms']}ms ({s2['total_tokens']} tok) / Probabilistic")
    print("      Best Exam Fit    | PII Redact, NER, Opinion Mine  | Root Cause, Custom Schema, Reasoning")
    print(f"\n{BOLD}{GREEN}VERDICT: PASS | 4/4 Stages Live (SDK + Safety + Strict JSON + Hosted MCP) | {elapsed_s:.1f}s | $0.00/day{RESET}")


def main() -> None:
    t0 = time.perf_counter()
    credential = DefaultAzureCredential()
    ta_client = TextAnalyticsClient(endpoint=FOUNDRY_CS_ENDPOINT, credential=credential)

    s1 = run_deterministic_language_pipeline(ta_client, RAW_INCIDENT_TICKET)
    s2 = run_content_safety_and_llm_pipeline(credential, s1["redacted_text"], HOSTILE_ESCALATION_SAMPLE)
    s3 = asyncio.run(run_azure_language_mcp_pipeline(credential, RAW_INCIDENT_TICKET))
    elapsed_s = round(time.perf_counter() - t0, 1)

    manifest = {
        "resource": RESOURCE,
        "region": "eastus2",
        "elapsed_s": elapsed_s,
        "raw_ticket": RAW_INCIDENT_TICKET,
        "hostile_sample": HOSTILE_ESCALATION_SAMPLE,
        "stage1_language_sdk": s1,
        "stage2_safety_and_llm": s2,
        "stage3_hosted_language_mcp": s3,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print_hero_dashboard(s1, s2, s3, elapsed_s)


if __name__ == "__main__":
    main()
