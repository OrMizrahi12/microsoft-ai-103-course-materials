"""Meridian FieldOps AI — Custom Web API Enrichment Skill (Exam AI-103 D5.3).

Implements the exact Azure AI Search WebApiSkill HTTP JSON contract:
  POST /enrich
  Request:  {"values": [{"recordId": "...", "data": {"text": "...", "title": "..."}}]}
  Response: {"values": [{"recordId": "...", "data": {...}, "errors": [], "warnings": []}]}

Extracts Meridian domain asset tags, Lockout/Tagout (LOTO) flags, risk tiers,
and modality classifications deterministically without paid hourly compute.
Also exposes `build_web_api_skill_definition()` for Entra ID Managed Identity
wiring (`auth_resource_id`, zero API keys) inside a Foundry IQ skillset.
"""
from __future__ import annotations

import json
import re
import threading
import time
from typing import Any

import uvicorn
from azure.search.documents.indexes.models import (
    InputFieldMappingEntry,
    OutputFieldMappingEntry,
    WebApiSkill,
)
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

ASSET_PATTERN = re.compile(
    r"\b(?:PUMP[- ]?P-?\d+|MCC-\d+[A-Z]-P\d+|OSHA[- ]?1910\.147|P\d+-MS-\d+|SOP-\d+)\b",
    re.IGNORECASE,
)
PSI_PATTERN = re.compile(r"\b(\d{2,4})\s*PSI\b", re.IGNORECASE)
LOTO_KEYWORDS = ("lockout", "locked out", "loto", "1910.147", "mcc-4b-p14", "isolate")


def classify_modality(title: str) -> str:
    """Classify the source file modality from its blob filename."""
    lower = title.lower()
    if lower.endswith(".pdf"):
        return "pdf_manual"
    if "diagram" in lower:
        return "diagram_image"
    if "scanned" in lower or "gauge" in lower or lower.endswith((".png", ".jpg")):
        return "scanned_image"
    if "radio" in lower or lower.endswith(".json"):
        return "audio_transcript"
    if "video" in lower or lower.endswith(".md"):
        return "video_log"
    return "document_text"


def enrich_single_record(record_id: str, data: dict[str, Any]) -> dict[str, Any]:
    """Enrich one Azure AI Search WebApiSkill record with safe error/warning handling."""
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    text = str(data.get("text") or "").strip()
    title = str(data.get("title") or "unknown").strip()

    if not text:
        warnings.append({"message": f"Empty text payload for recordId={record_id}"})
        return {
            "recordId": record_id,
            "data": {
                "asset_ids": [],
                "loto_required": False,
                "risk_tier": "STANDARD",
                "modality_class": classify_modality(title),
                "max_psi": 0,
            },
            "errors": errors,
            "warnings": warnings,
        }

    raw_assets = ASSET_PATTERN.findall(text)
    normalized_assets = sorted(
        {re.sub(r"\s+", "-", tag.upper()).replace("PUMP-P-", "PUMP-P") for tag in raw_assets}
    )
    psi_vals = [int(m) for m in PSI_PATTERN.findall(text)]
    max_psi = max(psi_vals) if psi_vals else 0

    lower = text.lower()
    loto_required = any(kw in lower for kw in LOTO_KEYWORDS)
    if max_psi >= 130 or ("over-pressure" in lower or "overpressure" in lower):
        risk_tier = "CRITICAL"
    elif loto_required or "cavitation" in lower or max_psi >= 110:
        risk_tier = "HIGH"
    else:
        risk_tier = "STANDARD"

    return {
        "recordId": record_id,
        "data": {
            "asset_ids": normalized_assets,
            "loto_required": loto_required,
            "risk_tier": risk_tier,
            "modality_class": classify_modality(title),
            "max_psi": max_psi,
        },
        "errors": errors,
        "warnings": warnings,
    }


async def enrich_endpoint(request: Request) -> JSONResponse:
    """Azure AI Search WebApiSkill POST /enrich handler."""
    try:
        payload = await request.json()
    except Exception as exc:
        return JSONResponse(
            {"values": [], "error": f"Invalid JSON body: {exc}"},
            status_code=400,
        )
    records = payload.get("values")
    if not isinstance(records, list):
        return JSONResponse(
            {"values": [], "error": "Payload must contain a list under 'values'"},
            status_code=400,
        )
    results = []
    for item in records:
        rid = str(item.get("recordId", ""))
        data = item.get("data") if isinstance(item.get("data"), dict) else {}
        results.append(enrich_single_record(rid, data))
    return JSONResponse({"values": results})


async def health_endpoint(_request: Request) -> JSONResponse:
    """Lightweight readiness probe for local verification."""
    return JSONResponse({"status": "ok", "skill": "meridian-custom-webapi-skill"})


app = Starlette(
    routes=[
        Route("/enrich", enrich_endpoint, methods=["POST"]),
        Route("/health", health_endpoint, methods=["GET"]),
    ]
)


def build_web_api_skill_definition(
    uri: str = "https://meridian-custom-skill.azurewebsites.net/enrich",
    auth_resource_id: str = "api://meridian-fieldops-custom-skill",
) -> WebApiSkill:
    """Build the Azure AI Search WebApiSkill SDK definition using Entra ID MI."""
    return WebApiSkill(
        name="custom-meridian-safety-enrich",
        description="Extracts Meridian asset tags, LOTO flag, risk tier, and modality.",
        context="/document/pages/*",
        uri=uri,
        http_method="POST",
        timeout="PT30S",
        batch_size=4,
        degree_of_parallelism=2,
        auth_resource_id=auth_resource_id,
        inputs=[
            InputFieldMappingEntry(name="text", source="/document/pages/*"),
            InputFieldMappingEntry(
                name="title", source="/document/metadata_storage_name"
            ),
        ],
        outputs=[
            OutputFieldMappingEntry(name="asset_ids", target_name="asset_ids"),
            OutputFieldMappingEntry(name="loto_required", target_name="loto_required"),
            OutputFieldMappingEntry(name="risk_tier", target_name="risk_tier"),
            OutputFieldMappingEntry(name="modality_class", target_name="modality_class"),
        ],
    )


class LocalSkillServer:
    """Context manager running our real Starlette WebApiSkill server on localhost."""

    def __init__(self, host: str = "127.0.0.1", port: int = 8781) -> None:
        self.host = host
        self.port = port
        self.config = uvicorn.Config(
            app, host=host, port=port, log_level="error", access_log=False
        )
        self.server = uvicorn.Server(self.config)
        self._thread = threading.Thread(target=self.server.run, daemon=True)

    @property
    def enrich_url(self) -> str:
        return f"http://{self.host}:{self.port}/enrich"

    def __enter__(self) -> "LocalSkillServer":
        self._thread.start()
        deadline = time.time() + 5.0
        while not self.server.started and time.time() < deadline:
            time.sleep(0.05)
        return self

    def __exit__(self, *_exc: object) -> None:
        self.server.should_exit = True
        self._thread.join(timeout=3.0)


if __name__ == "__main__":
    skill_def = build_web_api_skill_definition()
    print("=== AZURE AI SEARCH WebApiSkill DEFINITION (Entra ID MI, Zero API Keys) ===")
    print(json.dumps(skill_def.as_dict(), indent=2))
    sample = {
        "values": [
            {
                "recordId": "rec-1",
                "data": {
                    "title": "02_scanned_inspection_sheet_p14.png",
                    "text": "PUMP P-14 at 138 PSI. LOCKED OUT on MCC-4B-P14 per OSHA 1910.147.",
                },
            }
        ]
    }
    print("\n=== SAMPLE CONTRACT OUTPUT ===")
    out = [enrich_single_record(v["recordId"], v["data"]) for v in sample["values"]]
    print(json.dumps({"values": out}, indent=2))
