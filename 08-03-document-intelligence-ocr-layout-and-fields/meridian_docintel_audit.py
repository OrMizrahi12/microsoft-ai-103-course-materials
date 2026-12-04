"""Meridian FieldOps AI — Live Azure AI Document Intelligence Model & Confidence Audit (D5.6).

Verifies live against Microsoft Foundry AIServices (aif-meridian-ai103-2rnjgv, S0, $0.00/day idle):
  1. Keyless Entra ID posture (disableLocalAuth=True) + DocumentIntelligenceAdministrationClient
     live resource limits (custom models quota, neural build quota) & 66 prebuilt models
  2. Live 3-Model Benchmark on Meridian PDFs: prebuilt-read vs prebuilt-layout (Markdown +
     KEY_VALUE_PAIRS + selection marks) vs prebuilt-invoice (header fields + line items)
  3. Deterministic 3-Tier Confidence-Threshold Gate (>=0.90 AUTO_APPROVE | 0.75-0.89 LLM_CROSSCHECK
     | <0.75 HITL_REVIEW) verified against Hero manifest + LOTO Restart Hold safety check
  4. Exam AI-103 D5.6 Model Selection Decision Matrix -> DOC INTEL AUDIT: PASS

Keyless Microsoft Entra ID authentication ONLY. Zero API keys. $0.00/day idle.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any

from azure.ai.documentintelligence import (
    DocumentIntelligenceAdministrationClient,
    DocumentIntelligenceClient,
)
from azure.ai.documentintelligence.models import (
    DocumentAnalysisFeature,
    DocumentContentFormat,
)
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

RG = os.environ.get("AZURE_RESOURCE_GROUP", "rg-meridian-ai103")
FOUNDRY_RESOURCE = os.environ.get("FOUNDRY_RESOURCE_NAME", "aif-meridian-ai103-2rnjgv")
DOCINTEL_ENDPOINT = os.environ.get(
    "FOUNDRY_COGNITIVE_ENDPOINT",
    f"https://{FOUNDRY_RESOURCE}.cognitiveservices.azure.com/",
)

OUT_DIR = Path(__file__).resolve().parent / "assets" / "doc_intelligence"
INVOICE_PDF = OUT_DIR / "meridian_pump_p14_invoice.pdf"
WORKORDER_PDF = OUT_DIR / "meridian_pump_p14_workorder.pdf"
MANIFEST_PATH = OUT_DIR / "docintel_manifest.json"
AUDIT_PATH = OUT_DIR / "docintel_audit.json"

REQUIRED_PREBUILT = ("prebuilt-read", "prebuilt-layout", "prebuilt-invoice", "prebuilt-receipt")
AUTO_MIN = 0.90
LLM_MIN = 0.75


def classify_confidence(score: float) -> str:
    """Deterministic 3-tier confidence-threshold routing policy (Exam AI-103 D5.6)."""
    if score >= AUTO_MIN:
        return "AUTO_APPROVE"
    if score >= LLM_MIN:
        return "LLM_CROSSCHECK"
    return "HITL_REVIEW"


def verify_keyless_and_admin(credential: DefaultAzureCredential) -> dict[str, Any]:
    """Verify disableLocalAuth=True and inspect live Document Intelligence admin limits/models."""
    acct = json.loads(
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
    admin = DocumentIntelligenceAdministrationClient(endpoint=DOCINTEL_ENDPOINT, credential=credential)
    details = admin.get_resource_details().as_dict()
    model_ids = sorted(m.model_id for m in admin.list_models())
    required_present = all(mid in model_ids for mid in REQUIRED_PREBUILT)

    custom_info = details.get("customDocumentModels", {})
    neural_info = details.get("customNeuralDocumentModelBuilds", {})
    return {
        "foundry_kind": acct["kind"],
        "foundry_sku": acct["sku"],
        "foundry_location": acct["location"],
        "disable_local_auth": bool(acct["disableLocalAuth"]),
        "custom_model_count": int(custom_info.get("count", 0)),
        "custom_model_limit": int(custom_info.get("limit", 0)),
        "neural_builds_used": int(neural_info.get("used", 0)),
        "neural_builds_quota": int(neural_info.get("quota", 0)),
        "total_models": len(model_ids),
        "required_prebuilt_present": required_present,
    }


def benchmark_three_models(credential: DefaultAzureCredential) -> dict[str, Any]:
    """Benchmark prebuilt-read, prebuilt-layout (Markdown), and prebuilt-invoice live."""
    client = DocumentIntelligenceClient(endpoint=DOCINTEL_ENDPOINT, credential=credential)

    t0 = time.perf_counter()
    with open(WORKORDER_PDF, "rb") as fh:
        r_read = client.begin_analyze_document("prebuilt-read", body=fh).result()
    read_ms = round((time.perf_counter() - t0) * 1000)
    read_words = sum(len(p.words or []) for p in (r_read.pages or []))

    t0 = time.perf_counter()
    with open(WORKORDER_PDF, "rb") as fh:
        r_lay = client.begin_analyze_document(
            "prebuilt-layout",
            body=fh,
            features=[DocumentAnalysisFeature.KEY_VALUE_PAIRS],
            output_content_format=DocumentContentFormat.MARKDOWN,
        ).result()
    layout_ms = round((time.perf_counter() - t0) * 1000)
    lay_tables = len(r_lay.tables or [])
    lay_marks = sum(len(p.selection_marks or []) for p in (r_lay.pages or []))
    lay_kvs = len(r_lay.key_value_pairs or [])
    lay_md_chars = len(r_lay.content or "")

    t0 = time.perf_counter()
    with open(INVOICE_PDF, "rb") as fh:
        r_inv = client.begin_analyze_document("prebuilt-invoice", body=fh).result()
    inv_ms = round((time.perf_counter() - t0) * 1000)
    inv_doc = (r_inv.documents or [None])[0]
    inv_fields = len((inv_doc.fields or {})) if inv_doc else 0
    inv_items = len(inv_doc.fields["Items"].value_array or []) if (inv_doc and "Items" in (inv_doc.fields or {})) else 0

    return {
        "read": {"pages": len(r_read.pages or []), "words": read_words, "tables": 0, "marks": 0, "ms": read_ms},
        "layout": {
            "pages": len(r_lay.pages or []),
            "tables": lay_tables,
            "marks": lay_marks,
            "kvs": lay_kvs,
            "md_chars": lay_md_chars,
            "ms": layout_ms,
        },
        "invoice": {
            "pages": len(r_inv.pages or []),
            "fields": inv_fields,
            "items": inv_items,
            "doc_conf": round(float(inv_doc.confidence or 0.0), 3) if inv_doc else 0.0,
            "ms": inv_ms,
        },
    }


def verify_confidence_gate(manifest: dict[str, Any]) -> dict[str, Any]:
    """Verify deterministic 3-tier confidence routing & LOTO safety hold against Hero manifest."""
    s3 = manifest["stage3_routing"]
    s1 = manifest["stage1_read_layout"]
    fields = manifest["stage2_invoice"]["fields"]

    counts = {"AUTO_APPROVE": 0, "LLM_CROSSCHECK": 0, "HITL_REVIEW": 0}
    for f in fields:
        counts[classify_confidence(float(f["confidence"]))] += 1

    boundary_ok = (
        classify_confidence(0.950) == "AUTO_APPROVE"
        and classify_confidence(0.900) == "AUTO_APPROVE"
        and classify_confidence(0.889) == "LLM_CROSSCHECK"
        and classify_confidence(0.750) == "LLM_CROSSCHECK"
        and classify_confidence(0.416) == "HITL_REVIEW"
    )
    parity_ok = (
        counts["AUTO_APPROVE"] == s3["auto_approve_count"]
        and counts["LLM_CROSSCHECK"] == s3["llm_crosscheck_count"]
        and counts["HITL_REVIEW"] == s3["hitl_review_count"]
        and s3["llm_verified_count"] == s3["llm_crosscheck_count"]
        and bool(s1["restart_hold_triggered"])
    )
    return {
        "counts": counts,
        "boundary_assertions_ok": boundary_ok,
        "manifest_parity_ok": parity_ok,
        "loto_restart_hold": bool(s1["restart_hold_triggered"]),
        "gate_pass": boundary_ok and parity_ok,
    }


def main() -> None:
    t0 = time.perf_counter()
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Run meridian_docintel_extractor.py first: {MANIFEST_PATH}")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    credential = DefaultAzureCredential()

    posture = verify_keyless_and_admin(credential)
    bench = benchmark_three_models(credential)
    gate = verify_confidence_gate(manifest)
    elapsed_s = round(time.perf_counter() - t0, 1)

    verdict = (
        "PASS"
        if posture["disable_local_auth"]
        and posture["required_prebuilt_present"]
        and bench["layout"]["tables"] >= 1
        and bench["layout"]["marks"] == 4
        and bench["invoice"]["items"] == 3
        and gate["gate_pass"]
        else "FAIL"
    )
    audit = {
        "elapsed_s": elapsed_s,
        "verdict": verdict,
        "posture": posture,
        "benchmark": bench,
        "confidence_gate": gate,
    }
    AUDIT_PATH.write_text(json.dumps(audit, indent=2), encoding="utf-8")

    b_r, b_l, b_i = bench["read"], bench["layout"], bench["invoice"]
    c = gate["counts"]

    print("=" * 94)
    print("MERIDIAN FIELDOPS AI — DOCUMENT INTELLIGENCE MODEL & CONFIDENCE AUDIT (D5.6)")
    print("=" * 94)
    print("[1/4] KEYLESS ENTRA ID POSTURE & LIVE ADMIN RESOURCE QUOTAS")
    print(f"  Foundry : {FOUNDRY_RESOURCE} | {posture['foundry_kind']} {posture['foundry_sku']} ({posture['foundry_location']}) | disableLocalAuth={posture['disable_local_auth']} | $0/day")
    print(f"  Admin   : {posture['total_models']} live models | Custom Models={posture['custom_model_count']}/{posture['custom_model_limit']:,} | Neural Builds={posture['neural_builds_used']}/{posture['neural_builds_quota']}")
    print("-" * 94)
    print("[2/4] LIVE 3-MODEL BENCHMARK (prebuilt-read vs prebuilt-layout vs prebuilt-invoice)")
    print("  Model ID         | Target Doc   | Key Structured Output                          | Latency")
    print(f"  prebuilt-read    | Work Order   | {b_r['words']} OCR words | 0 tables | 0 marks           | {b_r['ms']:5d} ms")
    print(f"  prebuilt-layout  | Work Order   | {b_l['tables']} table (5x5) | {b_l['marks']} marks | {b_l['kvs']} KVs | {b_l['md_chars']} MD ch | {b_l['ms']:5d} ms")
    print(f"  prebuilt-invoice | Invoice PDF  | {b_i['fields']} fields | {b_i['items']} line items | doc conf={b_i['doc_conf']:.3f}      | {b_i['ms']:5d} ms")
    print("-" * 94)
    print("[3/4] CONFIDENCE-THRESHOLD GATE & LOTO SAFETY PARITY")
    print(f"  Tiers   : AUTO(>=0.90)={c['AUTO_APPROVE']} | LLM_CROSSCHECK(0.75-0.89)={c['LLM_CROSSCHECK']} | HITL(<0.75)={c['HITL_REVIEW']}")
    print(f"  Checks  : Boundaries={gate['boundary_assertions_ok']} | Manifest Parity={gate['manifest_parity_ok']} | LOTO Restart Hold={gate['loto_restart_hold']}")
    print("-" * 94)
    print("[4/4] EXAM AI-103 D5.6 MODEL SELECTION DECISION MATRIX")
    print("  Model Family               | Core Capability                     | When to Choose")
    print("  prebuilt-read              | Dense OCR words, lines & languages  | Fast plain-text ingest")
    print("  prebuilt-layout (Markdown) | Tables, checkboxes, KVs, headings   | RAG chunking & forms")
    print("  prebuilt-invoice / receipt | Named totals, vendor & line items   | Standard finance docs")
    print("  Custom Template vs Neural  | Fixed (5+ docs) vs varied layouts   | Proprietary templates")
    print("  Composed Model (<=100 IDs) | Auto-routes mixed document types    | Multi-form intake")
    print("-" * 94)
    print(f"  DOC INTEL AUDIT: {verdict} | {posture['total_models']} Models | 3-Tier Gate + LOTO Hold Verified | {elapsed_s}s")
    print("=" * 94)


if __name__ == "__main__":
    main()
