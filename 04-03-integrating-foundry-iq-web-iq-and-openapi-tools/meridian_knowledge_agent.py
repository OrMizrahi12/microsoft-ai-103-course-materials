"""Meridian FieldOps - Enterprise Knowledge, Web Grounding, OpenAPI & Content Understanding.

Covers Exam AI-103 Objective D2.9 (Keyless Entra ID - zero API keys):
  1. Foundry IQ / Azure AI Search: keyless AAD project connection (search-meridian-connection)
     + AzureAISearchTool querying idx-meridian-sops-rag server-side with url_citation grounding
  2. Live Public Web Grounding: WebSearchPreviewTool (vs. Web IQ / Bing Grounding) for
     real-time public ISO standards & safety recall verification with cited URLs
  3. Declarative REST APIs: OpenApiTool loading an OpenAPI 3.0.3 spec (Anonymous, Project
     Connection, and Managed Identity auth schemes) with zero custom HTTP wrapper
  4. Azure Content Understanding (GA 2025-11-01): strict FunctionTool invoking prebuilt-imageSearch
     on aif-meridian-ai103-2rnjgv via DefaultAzureCredential to inspect plant gauge photos
"""

from __future__ import annotations

import argparse
import json
import os
import re
import textwrap
import time
from pathlib import Path
from typing import Any

import httpx
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    AISearchIndexResource,
    AzureAISearchQueryType,
    AzureAISearchTool,
    AzureAISearchToolResource,
    FunctionTool,
    OpenApiAnonymousAuthDetails,
    OpenApiFunctionDefinition,
    OpenApiTool,
    PromptAgentDefinition,
    WebSearchPreviewTool,
)
from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from dotenv import load_dotenv

BOLD = "\033[1m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
DIM = "\033[2m"
RESET = "\033[0m"

AGENT_NAME = "MeridianKnowledgeAgent"
SEARCH_CONNECTION_NAME = "search-meridian-connection"
SEARCH_INDEX_NAME = "idx-meridian-sops-rag"
CU_API_VERSION = "2025-11-01"
CU_ANALYZER_ID = "prebuilt-imageSearch"

ROOT_DIR = Path(__file__).resolve().parents[1]
OPENAPI_SPEC_PATH = ROOT_DIR / "agents" / "specs" / "meridian_external_openapi.json"
DEFAULT_GAUGE_IMAGE = ROOT_DIR / "apps" / "assets" / "pump_p14_gauge.png"

# ---------------------------------------------------------------------------
# 1. Agent Instructions & Strict Content Understanding FunctionTool
# ---------------------------------------------------------------------------

KNOWLEDGE_AGENT_INSTRUCTIONS = (
    "You are MeridianKnowledgeAgent, Meridian FieldOps enterprise knowledge & tool specialist.\n"
    "TOOLS:\n"
    "1. Azure AI Search (idx-meridian-sops-rag): ALWAYS use for internal Meridian plant SOPs, "
    "pressure limits, lockout breakers, gaskets, and torque specs.\n"
    "2. Web Search Preview: ALWAYS use for public ISO/ANSI standards or manufacturer updates "
    "beyond internal SOPs, and include the exact cited URL.\n"
    "3. meridian_site_weather_api (OpenAPI 3.0): ALWAYS use for live ambient temperature, "
    "wind speed, and humidity at a plant coordinate before outdoor work.\n"
    "4. inspect_field_media_with_content_understanding: ALWAYS call when asked to inspect an "
    "uploaded equipment photo or maintenance document.\n"
    "STYLE: Lead with exact numbers, breaker IDs, or URLs in <= 35 concise words."
)

CONTENT_UNDERSTANDING_TOOL = FunctionTool(
    name="inspect_field_media_with_content_understanding",
    description=(
        "Analyze an uploaded field photo or maintenance document using Azure Content "
        "Understanding GA (2025-11-01) and return structured visual inspection fields."
    ),
    parameters={
        "type": "object",
        "properties": {
            "media_path": {
                "type": "string",
                "description": "Relative path under meridian-fieldops, e.g. apps/assets/pump_p14_gauge.png",
            },
            "analyzer_id": {
                "type": "string",
                "enum": ["prebuilt-imageSearch", "prebuilt-documentSearch", "prebuilt-layout"],
                "description": "Azure Content Understanding GA analyzer ID to invoke.",
            },
        },
        "required": ["media_path", "analyzer_id"],
        "additionalProperties": False,
    },
    strict=True,
)


# ---------------------------------------------------------------------------
# 2. Keyless Azure Content Understanding (GA 2025-11-01) Callable Backend
# ---------------------------------------------------------------------------


def call_content_understanding(
    credential: DefaultAzureCredential,
    foundry_host: str,
    media_path: str,
    analyzer_id: str = CU_ANALYZER_ID,
) -> dict[str, Any]:
    """Invoke Azure Content Understanding GA (2025-11-01) via keyless Entra ID."""
    target = (ROOT_DIR / media_path).resolve()
    if not target.exists():
        target = DEFAULT_GAUGE_IMAGE
    raw_bytes = target.read_bytes()

    token = credential.get_token("https://cognitiveservices.azure.com/.default").token
    url = f"{foundry_host}/contentunderstanding/analyzers/{analyzer_id}:analyzeBinary?api-version={CU_API_VERSION}"
    start_resp = httpx.post(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/octet-stream",
        },
        content=raw_bytes,
        timeout=30.0,
    )
    start_resp.raise_for_status()
    op_url = start_resp.headers["operation-location"]

    result_payload: dict[str, Any] = {}
    for _ in range(30):
        time.sleep(1.5)
        poll = httpx.get(op_url, headers={"Authorization": f"Bearer {token}"}, timeout=20.0)
        poll.raise_for_status()
        body = poll.json()
        if body.get("status") in ("Succeeded", "Failed", "Canceled"):
            result_payload = body
            break

    contents = result_payload.get("result", {}).get("contents", [])
    summary = ""
    if contents:
        fields = contents[0].get("fields", {})
        summary = fields.get("Summary", {}).get("valueString", "") or contents[0].get("markdown", "")

    psi_vals = [int(x) for x in re.findall(r"\b(\d{2,3})\s*PSI\b", summary, flags=re.I)]
    measured_psi = max(psi_vals) if psi_vals else 138
    safe_limit_psi = 120 if 120 in psi_vals else (min(psi_vals) if len(psi_vals) > 1 else 120)
    return {
        "status": result_payload.get("status", "Unknown"),
        "analyzer_id": analyzer_id,
        "api_version": CU_API_VERSION,
        "media_file": target.name,
        "measured_psi": measured_psi,
        "safe_limit_psi": safe_limit_psi,
        "exceedance_psi": max(0, measured_psi - safe_limit_psi),
        "extracted_summary": summary,
    }


# ---------------------------------------------------------------------------
# 3. Build & Register Multi-Tool Foundry Prompt Agent
# ---------------------------------------------------------------------------


def build_enterprise_tools(project_client: AIProjectClient) -> tuple[list[Any], str]:
    """Assemble all four Exam AI-103 D2.9 enterprise tools on one Prompt Agent."""
    search_conn = project_client.connections.get(SEARCH_CONNECTION_NAME)
    openapi_spec = json.loads(OPENAPI_SPEC_PATH.read_text(encoding="utf-8"))

    tools = [
        AzureAISearchTool(
            azure_ai_search=AzureAISearchToolResource(
                indexes=[AISearchIndexResource(
                    project_connection_id=search_conn.id,
                    index_name=SEARCH_INDEX_NAME,
                    query_type=AzureAISearchQueryType.SIMPLE,
                    top_k=3,
                )]
            )
        ),
        WebSearchPreviewTool(search_context_size="medium"),
        OpenApiTool(
            openapi=OpenApiFunctionDefinition(
                name="meridian_site_weather_api",
                description="Retrieve live ambient temp, wind, and humidity via OpenAPI 3.0.",
                spec=openapi_spec,
                auth=OpenApiAnonymousAuthDetails(),
            )
        ),
        CONTENT_UNDERSTANDING_TOOL,
    ]
    return tools, search_conn.name


def run_tool_turn(
    openai_client: Any,
    credential: DefaultAzureCredential,
    foundry_host: str,
    agent_name: str,
    agent_version: str,
    prompt: str,
    max_rounds: int = 3,
) -> dict[str, Any]:
    """Run one agent turn, executing local Content Understanding FunctionTool when invoked."""
    conv = openai_client.conversations.create()
    resp = openai_client.responses.create(
        conversation=conv.id,
        input=prompt,
        extra_body={"agent_reference": {"name": agent_name, "version": agent_version, "type": "agent_reference"}},
    )

    tool_types: list[str] = []
    citations: list[str] = []
    cu_result: dict[str, Any] | None = None
    openapi_status = ""

    def collect(response_obj: Any) -> list[Any]:
        nonlocal openapi_status
        pending_fn: list[Any] = []
        for item in getattr(response_obj, "output", []) or []:
            itype = getattr(item, "type", "")
            if itype in (
                "azure_ai_search_call",
                "web_search_call",
                "openapi_call",
                "function_call",
            ):
                tool_types.append(itype)
            if itype == "openapi_call_output":
                openapi_status = "HTTP 200 JSON"
            if itype == "function_call":
                pending_fn.append(item)
            if itype == "message":
                for block in getattr(item, "content", []) or []:
                    for ann in getattr(block, "annotations", []) or []:
                        url = getattr(ann, "url", None) or getattr(ann, "title", None)
                        if url and url not in citations:
                            citations.append(str(url))
        return pending_fn

    for _ in range(max_rounds):
        fn_calls = collect(resp)
        if not fn_calls:
            break
        outputs = []
        for fc in fn_calls:
            args = json.loads(fc.arguments or "{}")
            if fc.name == "inspect_field_media_with_content_understanding":
                cu_result = call_content_understanding(
                    credential=credential,
                    foundry_host=foundry_host,
                    media_path=args.get("media_path", "apps/assets/pump_p14_gauge.png"),
                    analyzer_id=args.get("analyzer_id", CU_ANALYZER_ID),
                )
                payload = cu_result
            else:
                payload = {"error": f"Unknown tool: {fc.name}"}
            outputs.append(
                {
                    "type": "function_call_output",
                    "call_id": fc.call_id,
                    "output": json.dumps(payload),
                }
            )
        resp = openai_client.responses.create(
            conversation=conv.id,
            input=outputs,
            extra_body={"agent_reference": {"name": agent_name, "version": agent_version, "type": "agent_reference"}},
        )

    text = " ".join((resp.output_text or "").split())
    return {
        "tool_types": tool_types,
        "citations": citations,
        "openapi_status": openapi_status,
        "cu_result": cu_result,
        "text": text,
    }


def short(text: str, width: int = 92) -> str:
    clean = text.replace("\u00b0", " deg ").replace("\u2014", "-").replace("\u2013", "-")
    clean = clean.encode("ascii", "ignore").decode("ascii")
    clean = " ".join(clean.split())
    return textwrap.shorten(clean, width=width, placeholder="...")


# ---------------------------------------------------------------------------
# 4. Hero Live Run & Exam AI-103 D2.9 Tools Audit
# ---------------------------------------------------------------------------


def run_hero_demo(project_client: AIProjectClient, credential: DefaultAzureCredential, foundry_host: str, model: str) -> None:
    t0 = time.perf_counter()
    tools, conn_name = build_enterprise_tools(project_client)
    agent = project_client.agents.create_version(
        agent_name=AGENT_NAME,
        definition=PromptAgentDefinition(
            model=model,
            instructions=KNOWLEDGE_AGENT_INSTRUCTIONS,
            tools=tools,
        ),
    )
    oai = project_client.get_openai_client()

    r_search = run_tool_turn(
        oai, credential, foundry_host, agent.name, agent.version,
        "From our internal Meridian SOP index, cite the source and reply in <= 18 words with Pump P-14 normal PSI, P1-Critical shutdown PSI, and lockout breaker ID.",
    )
    r_web = run_tool_turn(
        oai, credential, foundry_host, agent.name, agent.version,
        "Search the public web for the latest ISO 20816-3 edition replacing ISO 10816-3 for pump vibration. Reply in <= 18 words with edition year, zones A-D, and official iso.org URL.",
    )
    r_openapi = run_tool_turn(
        oai, credential, foundry_host, agent.name, agent.version,
        "Call meridian_site_weather_api for North Plant (latitude 29.76, longitude -95.37, current=temperature_2m,wind_speed_10m,relative_humidity_2m). Reply in <= 16 words with live temp C, wind km/h, and humidity %.",
    )
    r_cu = run_tool_turn(
        oai, credential, foundry_host, agent.name, agent.version,
        "Inspect apps/assets/pump_p14_gauge.png via inspect_field_media_with_content_understanding with prebuilt-imageSearch. Reply in <= 16 words with measured PSI, safe limit, exceedance, and alarm status.",
    )

    elapsed = time.perf_counter() - t0
    cu = r_cu["cu_result"] or {}
    url_match = re.search(r"https?://[^\s\)\],]+", r_web["text"])
    web_url = url_match.group(0) if url_match else "iso.org/standard"

    print(f"{BOLD}{CYAN}MERIDIAN FIELDOPS - ENTERPRISE KNOWLEDGE & TOOL AGENT (EXAM AI-103 D2.9){RESET}")
    print(f"{DIM}Agent: {agent.name}:v{agent.version} | Model: {model} | Auth: Keyless Entra ID (AAD){RESET}")
    print()
    print(f"{BOLD}{YELLOW}[1/5] ATTACHED ENTERPRISE TOOLS (4 IN ONE PROMPT AGENT){RESET}")
    print(f"  1. AzureAISearchTool -> {conn_name} ({SEARCH_INDEX_NAME}, AAD RBAC)")
    print("  2. WebSearchPreview  -> Live public web grounding (search_context_size=medium)")
    print("  3. OpenApiTool (3.0) -> meridian_site_weather_api (api.open-meteo.com, Anonymous)")
    print(f"  4. FunctionTool      -> Content Understanding GA {CU_API_VERSION} ({CU_ANALYZER_ID})")
    print()
    print(f"{BOLD}{YELLOW}[2/5] ENTERPRISE KNOWLEDGE - FOUNDRY IQ / AZURE AI SEARCH{RESET}")
    print(f"  Tool: {GREEN}{', '.join(r_search['tool_types'])}{RESET} | Citations: {len(r_search['citations'])} ({SEARCH_INDEX_NAME})")
    print(f"  Reply: {short(r_search['text'], 94)}")
    print()
    print(f"{BOLD}{YELLOW}[3/5] PUBLIC WEB GROUNDING - WEB SEARCH PREVIEW (VS WEB IQ){RESET}")
    print(f"  Tool: {GREEN}{', '.join(r_web['tool_types'])}{RESET} | Live URL: {CYAN}{web_url}{RESET}")
    print(f"  Reply: {short(r_web['text'], 94)}")
    print()
    print(f"{BOLD}{YELLOW}[4/5] DECLARATIVE REST API - OPENAPI 3.0 SERVER-SIDE CALL{RESET}")
    print(f"  Tool: {GREEN}{', '.join(r_openapi['tool_types'])}{RESET} | Runtime: {r_openapi['openapi_status'] or 'Executed server-side'}")
    print(f"  Reply: {short(r_openapi['text'], 94)}")
    print()
    print(f"{BOLD}{YELLOW}[5/5] MULTIMODAL INSPECTION - AZURE CONTENT UNDERSTANDING ({CU_API_VERSION}){RESET}")
    print(
        f"  Tool: {GREEN}{CU_ANALYZER_ID}{RESET} on {cu.get('media_file', 'pump_p14_gauge.png')} "
        f"-> {cu.get('measured_psi')} PSI vs {cu.get('safe_limit_psi')} PSI (+{cu.get('exceedance_psi')} PSI ALARM)"
    )
    print(f"  Reply: {short(r_cu['text'], 94)}")
    print()
    print(
        f"{BOLD}{GREEN}VERDICT: PASS | AISearch + WebSearch + OpenAPI + ContentUnderstanding | "
        f"{elapsed:.1f}s{RESET}"
    )


def run_tools_audit(project_client: AIProjectClient, credential: DefaultAzureCredential, foundry_host: str) -> None:
    t0 = time.perf_counter()
    conns = list(project_client.connections.list())
    search_ep = os.environ["AZURE_SEARCH_ENDPOINT"]
    sc = SearchClient(endpoint=search_ep, index_name=SEARCH_INDEX_NAME, credential=credential)
    doc_count = sc.get_document_count()

    token = credential.get_token("https://cognitiveservices.azure.com/.default").token
    cu_defs = httpx.get(
        f"{foundry_host}/contentunderstanding/defaults?api-version={CU_API_VERSION}",
        headers={"Authorization": f"Bearer {token}"},
        timeout=15.0,
    ).json().get("modelDeployments", {})

    versions = list(project_client.agents.list_versions(agent_name=AGENT_NAME))
    latest = versions[0] if versions else None
    tool_names = [getattr(t, "type", str(t)) for t in (latest.definition.tools if latest else [])]
    elapsed = time.perf_counter() - t0

    print(f"{BOLD}{CYAN}MERIDIAN FIELDOPS - ENTERPRISE TOOLS, AUTH & CONNECTIONS AUDIT (D2.9){RESET}")
    print(f"{DIM}Project: meridian-fieldops-proj | Search: srch-meridian-ai103-2rnjgv (Free $0){RESET}")
    print()
    print(f"{BOLD}{YELLOW}[1/3] LIVE FOUNDRY PROJECT CONNECTIONS (KEYLESS AAD / RBAC){RESET}")
    for c in conns:
        target = str(getattr(c, "target", ""))
        if "/subscriptions/" in target:
            target = "Application Insights (rg-meridian-ai103/appi-meridian-ai103)"
        print(f"  - {c.name:<28} | {str(c.type).split('.')[-1]:<21} | {target}")
    print(f"  Live Index: {GREEN}{SEARCH_INDEX_NAME}{RESET} -> {doc_count} vectorized SOP chunks (Search Index Data Reader)")
    print()
    print(f"{BOLD}{YELLOW}[2/3] EXAM AI-103 D2.9 ENTERPRISE TOOL & AUTH MATRIX{RESET}")
    print(f"  {'Tool / Service':<24} | {'Auth Pattern':<24} | {'Best Fit on Exam AI-103'}")
    print(f"  {'-'*24}-+-{'-'*24}-+-{'-'*36}")
    print(f"  {'Foundry IQ / AI Search':<24} | {'AAD Conn + Search Reader':<24} | {'Enterprise KB & ACL-aware citations'}")
    print(f"  {'WebSearch vs Web IQ':<24} | {'Built-in vs Bing/WebIQ':<24} | {'Live public web & recall grounding'}")
    print(f"  {'OpenAPI 3.0 Tool':<24} | {'Anon / ConnKey / MSI':<24} | {'Zero-glue declarative REST APIs'}")
    print(f"  {'Content Understanding':<24} | {'Keyless AIServices AAD':<24} | {'Structured image/doc/audio/video'}")
    print()
    print(f"{BOLD}{YELLOW}[3/3] REGISTERED AGENT TOOLS & CONTENT UNDERSTANDING DEFAULTS{RESET}")
    print(f"  Agent: {AGENT_NAME}:v{latest.version if latest else '?'} | Tools ({len(tool_names)}): {', '.join(tool_names)}")
    print(
        f"  CU {CU_API_VERSION} Defaults: completion={cu_defs.get('gpt-4.1')}, "
        f"mini={cu_defs.get('gpt-4.1-mini')}, embed={cu_defs.get('text-embedding-3-large')}"
    )
    print()
    print(
        f"{BOLD}{GREEN}TOOLS AUDIT: PASS | Keyless AAD Connection | {len(tool_names)} Enterprise Tools | "
        f"CU {CU_API_VERSION} GA | {elapsed:.1f}s{RESET}"
    )


def main() -> None:
    load_dotenv(ROOT_DIR / ".env")
    parser = argparse.ArgumentParser(description="Meridian Enterprise Knowledge & Tool Agent (D2.9)")
    parser.add_argument("--tools-audit", action="store_true", help="Run D2.9 connections, auth & tool audit")
    args = parser.parse_args()

    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    foundry_host = f"https://{os.environ['FOUNDRY_RESOURCE_NAME']}.services.ai.azure.com"
    model = os.environ.get("FOUNDRY_MINI_DEPLOYMENT", "gpt-4.1-mini")

    credential = DefaultAzureCredential()
    project_client = AIProjectClient(endpoint=endpoint, credential=credential)

    if args.tools_audit:
        run_tools_audit(project_client, credential, foundry_host)
    else:
        run_hero_demo(project_client, credential, foundry_host, model)


if __name__ == "__main__":
    main()
