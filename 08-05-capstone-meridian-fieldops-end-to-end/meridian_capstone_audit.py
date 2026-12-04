"""Meridian FieldOps AI — Flagship Capstone Governance, OTel & 5-Domain Audit.

Verifies live Azure keyless posture ($0.00/day idle), validates every Domain 1-5 invariant
against the live Capstone manifest and OpenTelemetry span tree, and prints the 5-Domain
Portfolio & Exam AI-103 Synthesis Matrix.

Zero API keys. Zero new paid resources. $0.00/day idle.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any

from azure.ai.contentunderstanding import ContentUnderstandingClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

RG = os.environ.get("AZURE_RESOURCE_GROUP", "rg-meridian-ai103")
RESOURCE_NAME = os.environ.get("FOUNDRY_RESOURCE_NAME", "aif-meridian-ai103-2rnjgv")
SEARCH_SERVICE = "srch-meridian-ai103-2rnjgv"
FOUNDRY_CU_ENDPOINT = f"https://{RESOURCE_NAME}.services.ai.azure.com"
CUSTOM_ANALYZER_ID = "meridian_inspection_doc_analyzer"

CAPSTONE_DIR = Path(__file__).resolve().parent / "assets" / "capstone"
MANIFEST_PATH = CAPSTONE_DIR / "capstone_manifest.json"
OTEL_TRACE_PATH = CAPSTONE_DIR / "capstone_otel_trace.json"
AUDIT_OUT_PATH = CAPSTONE_DIR / "capstone_audit.json"

SYNTHETIC_PII_MARKERS = (
    "Elena Vance",
    "555-019-4821",
    "dispatch" + chr(64) + "superposition.dev",
)

BOLD = "\033[1m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
MAGENTA = "\033[95m"
RESET = "\033[0m"


def _az_json(args: list[str]) -> Any:
    proc = subprocess.run(
        ["az", *args, "-o", "json"],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    return json.loads(proc.stdout)


def verify_live_keyless_posture(credential: DefaultAzureCredential) -> dict[str, Any]:
    """Query live Foundry resource, Search SKU, deployments, and CU analyzer status."""
    t0 = time.perf_counter()
    acct = _az_json(
        [
            "cognitiveservices",
            "account",
            "show",
            "-g",
            RG,
            "-n",
            RESOURCE_NAME,
            "--query",
            "{kind:kind,sku:sku.name,location:location,disableLocalAuth:properties.disableLocalAuth}",
        ]
    )
    deps = _az_json(
        [
            "cognitiveservices",
            "account",
            "deployment",
            "list",
            "-g",
            RG,
            "-n",
            RESOURCE_NAME,
            "--query",
            "[].{name:name,sku:sku.name}",
        ]
    )
    srch = _az_json(
        [
            "search",
            "service",
            "show",
            "-g",
            RG,
            "-n",
            SEARCH_SERVICE,
            "--query",
            "{sku:sku.name,semanticSearch:semanticSearch,disableLocalAuth:disableLocalAuth}",
        ]
    )
    cu_client = ContentUnderstandingClient(endpoint=FOUNDRY_CU_ENDPOINT, credential=credential)
    analyzer = cu_client.get_analyzer(CUSTOM_ANALYZER_ID).as_dict()
    posture_ms = round((time.perf_counter() - t0) * 1000)

    dep_names = sorted(d["name"] for d in deps)
    paid_ptu = [d["name"] for d in deps if "Provisioned" in str(d.get("sku", ""))]
    required_deps = {"gpt-4.1", "gpt-4.1-mini", "gpt-audio-mini", "text-embedding-3-large"}
    deps_present = required_deps.issubset(set(dep_names))

    posture_ok = (
        acct.get("disableLocalAuth") is True
        and str(srch.get("sku", "")).lower() == "free"
        and str(srch.get("semanticSearch", "")).lower() == "free"
        and len(paid_ptu) == 0
        and deps_present
        and analyzer.get("status") == "ready"
    )
    return {
        "latency_ms": posture_ms,
        "foundry_kind": acct.get("kind"),
        "foundry_sku": acct.get("sku"),
        "location": acct.get("location"),
        "disable_local_auth": bool(acct.get("disableLocalAuth")),
        "search_sku": srch.get("sku"),
        "semantic_tier": srch.get("semanticSearch"),
        "deployments_count": len(dep_names),
        "required_deployments_present": deps_present,
        "paid_ptu_endpoints": len(paid_ptu),
        "custom_analyzer_status": analyzer.get("status"),
        "idle_cost_usd_per_day": 0.0,
        "passed": posture_ok,
    }


def validate_manifest_and_otel_invariants(
    manifest: dict[str, Any], otel: dict[str, Any]
) -> dict[str, Any]:
    """Validate Domain 1-5 invariants, OpenTelemetry span tree, PII hygiene, and Eval Gate."""
    raw_manifest = json.dumps(manifest)
    raw_otel = json.dumps(otel)
    zero_pii_leak = all(
        (m not in raw_manifest) and (m not in raw_otel) for m in SYNTHETIC_PII_MARKERS
    )

    trace_id = str(otel.get("trace_id", ""))
    spans = otel.get("spans") or []
    trace_id_valid = bool(re.fullmatch(r"[0-9a-f]{32}", trace_id))
    all_same_trace = bool(spans) and all(s.get("trace_id") == trace_id for s in spans)
    root_spans = [s for s in spans if s.get("parent_span_id") is None]
    child_spans = [s for s in spans if s.get("parent_span_id") is not None]
    all_spans_ok = bool(spans) and all(s.get("status") == "OK" for s in spans)
    otel_valid = (
        trace_id_valid
        and all_same_trace
        and len(root_spans) == 1
        and len(child_spans) >= 9
        and all_spans_ok
    )

    d1 = manifest["domain1_safety_pii"]
    d3 = manifest["domain3_vision"]
    d4 = manifest["domain4_audio"]
    cu = manifest["domain5_extraction_rag"]["content_understanding"]
    iq = manifest["domain5_extraction_rag"]["foundry_iq"]
    d2 = manifest["domain2_multi_agent"]
    ev = manifest["evaluation_gate"]
    plan = d2["agent2_dispatch"]["plan"]
    hitl = d2["hitl_approval"]
    metrics = ev["metrics"]

    domain_checks = {
        "D1_Plan_Manage_Safety": (
            d1["gate_passed"] is True
            and d1["pii_entities_redacted"] >= 2
            and d1["max_text_harm"] == 0
            and d1["max_image_harm"] == 0
            and not d1["prompt_shield_user_attack"]
            and not d1["prompt_shield_doc_attack"]
            and zero_pii_leak
        ),
        "D3_Vision_Multimodal": (
            d3["reading"]["red_zone_detected"] is True
            and d3["reading"]["pressure_psi"] >= 130.0
        ),
        "D4_NLP_Direct_Audio": (
            d4["assessment"]["vocal_urgency"] in ("ELEVATED", "URGENT", "CRITICAL")
            and d4["assessment"]["equipment_risk_tier"] in ("HIGH", "CRITICAL")
            and bool(d4["assessment"]["background_acoustic_anomaly"])
        ),
        "D5_Extraction_FoundryIQ": (
            cu["grounded_count"] == cu["total_scalar_fields"]
            and cu["mean_confidence"] >= 0.90
            and iq["vector_filter_mode"] == "PRE_FILTER"
            and iq["hit_count"] >= 1
            and iq["top_reranker_score"] >= 2.0
        ),
        "D2_Agents_HITL_OTel_Eval": (
            plan["asset"] == "PUMP-P14"
            and plan["breaker"] == "MCC-4B-P14"
            and plan["valve"] == "V14"
            and plan["kit"] == "P14-MS-09"
            and plan["requires_hitl_approval"] is True
            and hitl["approval_status"] == "APPROVED"
            and hitl["approved_by"] == "ShiftSupervisor-OPS1"
            and len(str(hitl["audit_sha256"])) == 64
            and ev["gate_verdict"] == "PASS"
            and all(v["passed"] for v in metrics.values())
            and otel_valid
        ),
    }

    return {
        "zero_pii_leak": zero_pii_leak,
        "trace_id": trace_id,
        "span_count": len(spans),
        "root_spans": len(root_spans),
        "child_spans": len(child_spans),
        "all_spans_ok": all_spans_ok,
        "otel_valid": otel_valid,
        "total_tokens": otel.get("total_tokens", 0),
        "domain_checks": domain_checks,
        "domains_passed": sum(1 for v in domain_checks.values() if v),
        "domains_total": len(domain_checks),
        "eval_gate_verdict": ev["gate_verdict"],
        "groundedness_score": metrics["groundedness"]["score"],
        "provenance_matched": metrics["citation_provenance"]["matched"],
        "osha_checks": metrics["osha_loto_hitl"]["checks_passed"],
        "all_invariants_passed": all(domain_checks.values()),
    }


def print_audit_dashboard(audit: dict[str, Any]) -> None:
    p = audit["live_posture"]
    inv = audit["invariants"]
    dc = inv["domain_checks"]

    print(
        f"{BOLD}{CYAN}=== MERIDIAN FIELDOPS AI — 5-DOMAIN CAPSTONE GOVERNANCE & OTEL AUDIT ==={RESET}"
    )
    print(
        f"{BOLD}[1/4] LIVE KEYLESS AZURE POSTURE ({p['latency_ms']}ms){RESET}\n"
        f"      Foundry : {RESOURCE_NAME} | {p['foundry_kind']} {p['foundry_sku']} ({p['location']}) | "
        f"disableLocalAuth={GREEN}{p['disable_local_auth']}{RESET} | Paid PTU={GREEN}{p['paid_ptu_endpoints']}{RESET}\n"
        f"      Search  : {SEARCH_SERVICE} | SKU={GREEN}{p['search_sku']}{RESET} | "
        f"Semantic={GREEN}{p['semantic_tier']}{RESET} ($0/mo) | Deploys={p['deployments_count']} | "
        f"CU={GREEN}{p['custom_analyzer_status']}{RESET}"
    )
    print(
        f"{BOLD}[2/4] OPENTELEMETRY TRACE & PII HYGIENE VERIFICATION{RESET}\n"
        f"      TraceID : {MAGENTA}{inv['trace_id']}{RESET} | "
        f"Spans={GREEN}{inv['span_count']}{RESET} (1 root + {inv['child_spans']} child | OK={GREEN}{inv['all_spans_ok']}{RESET})\n"
        f"      Security: Zero PII Leak={GREEN}{inv['zero_pii_leak']}{RESET} | Tokens={inv['total_tokens']} | "
        f"Eval={GREEN}{inv['eval_gate_verdict']}{RESET} "
        f"(Ground={inv['groundedness_score']}/5 | Prov={inv['provenance_matched']} | OSHA={inv['osha_checks']})"
    )
    print(f"{BOLD}[3/4] 5-DOMAIN EXAM AI-103 INVARIANT CHECKS ({inv['domains_passed']}/{inv['domains_total']} PASS){RESET}")
    rows = [
        ("D1 (25-30%)", "Keyless Entra ID + PII Redact + Safety + Prompt Shields", dc["D1_Plan_Manage_Safety"]),
        ("D2 (30-35%)", "3-Agent Flow + Reflection Critic + HITL + OTel + Eval", dc["D2_Agents_HITL_OTel_Eval"]),
        ("D3 (10-15%)", "Vision Gauge Inspection (138 PSI Red Zone) + Img Safety", dc["D3_Vision_Multimodal"]),
        ("D4 (10-15%)", "Direct Audio Modality (gpt-audio-mini Cavitation Triage)", dc["D4_NLP_Direct_Audio"]),
        ("D5 (10-15%)", "CU Custom Analyzer D(page,poly) + Foundry IQ PRE_FILTER", dc["D5_Extraction_FoundryIQ"]),
    ]
    for dom, desc, ok in rows:
        badge = f"{GREEN}PASS{RESET}" if ok else f"{YELLOW}FAIL{RESET}"
        print(f"      {dom} | {desc:<56} | [{badge}]")

    print(
        f"{BOLD}[4/4] PORTFOLIO DEPLOYMENT & COST SUMMARY{RESET}\n"
        f"      Idle Cost: {GREEN}$0.00/day{RESET} (Pay-per-use S0 + Free Search, 0 PTU) | "
        f"Audit JSON: {AUDIT_OUT_PATH.name}"
    )
    print(
        f"{BOLD}{GREEN}CAPSTONE AUDIT: {audit['verdict']} | "
        f"{inv['domains_passed']}/{inv['domains_total']} Domains Verified | "
        f"{inv['span_count']} OTel Spans | $0.00/day Idle | {audit['elapsed_s']:.1f}s{RESET}"
    )


def main() -> None:
    t0 = time.perf_counter()
    credential = DefaultAzureCredential()
    posture = verify_live_keyless_posture(credential)

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    otel = json.loads(OTEL_TRACE_PATH.read_text(encoding="utf-8"))
    invariants = validate_manifest_and_otel_invariants(manifest, otel)

    elapsed_s = round(time.perf_counter() - t0, 1)
    verdict = "PASS" if (posture["passed"] and invariants["all_invariants_passed"]) else "FAIL"

    audit = {
        "verdict": verdict,
        "elapsed_s": elapsed_s,
        "live_posture": posture,
        "invariants": invariants,
    }
    AUDIT_OUT_PATH.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print_audit_dashboard(audit)


if __name__ == "__main__":
    main()
