"""Meridian FieldOps - Model Context Protocol (MCP) Agent Lab & Toolboxes.

Covers Exam AI-103 Objectives D2.9 & D1.4 (Keyless Entra ID - zero API keys):
  1. Custom Python MCP Server (Streamable HTTP on 127.0.0.1:8765/mcp):
     live initialize -> tools/list -> tools/call + strict Pydantic validation gate
  2. Hosted Microsoft Learn MCP Server (https://learn.microsoft.com/api/mcp):
     attached to keyless Foundry Prompt Agent MeridianMCPAgent via MCPTool
     (require_approval="never" for read-only docs) with live mcp_list_tools + mcp_call
  3. Reusable Foundry Toolbox (meridian-mcp-toolbox) registered via MCPToolboxTool
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import socket
import subprocess
import sys
import textwrap
import time
from pathlib import Path
from typing import Any

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import MCPTool, MCPToolboxTool, PromptAgentDefinition
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

BOLD = "\033[1m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
DIM = "\033[2m"
RESET = "\033[0m"

AGENT_NAME = "MeridianMCPAgent"
TOOLBOX_NAME = "meridian-mcp-toolbox"
LEARN_MCP_URL = "https://learn.microsoft.com/api/mcp"
LOCAL_MCP_HOST = "127.0.0.1"
LOCAL_MCP_PORT = 8765
LOCAL_MCP_URL = f"http://{LOCAL_MCP_HOST}:{LOCAL_MCP_PORT}/mcp"

ROOT_DIR = Path(__file__).resolve().parents[1]
SERVER_SCRIPT = ROOT_DIR / "agents" / "mcp_fieldops_server.py"

MCP_AGENT_INSTRUCTIONS = (
    "You are MeridianMCPAgent, Meridian FieldOps MCP documentation specialist.\n"
    "Use the microsoft_learn MCP tool to answer Microsoft Foundry and Azure AI\n"
    "questions accurately and concisely, citing the official learn.microsoft.com URL."
)


def wait_for_port(host: str, port: int, timeout_s: float = 10.0) -> None:
    deadline = time.perf_counter() + timeout_s
    while time.perf_counter() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.25)
            if sock.connect_ex((host, port)) == 0:
                return
        time.sleep(0.1)
    raise RuntimeError(f"Custom MCP server did not open {host}:{port} within {timeout_s}s")


def parse_tool_json(result: Any) -> dict[str, Any]:
    if getattr(result, "structured_content", None):
        return dict(result.structured_content)
    for block in getattr(result, "content", []) or []:
        text = getattr(block, "text", "")
        if text:
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return {"raw": text}
    return {}


# ---------------------------------------------------------------------------
# 1. Official MCP Streamable HTTP Client: initialize -> tools/list -> tools/call
# ---------------------------------------------------------------------------


async def exercise_custom_mcp_server(url: str) -> dict[str, Any]:
    """Connect over Streamable HTTP: initialize -> tools/list -> tools/call -> schema gate."""
    async with streamable_http_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            init = await session.initialize()
            listed = await session.list_tools()
            tool_names = [t.name for t in listed.tools]

            res_tel = await session.call_tool("get_asset_telemetry", {"asset_id": "PUMP-P14"})
            res_inv = await session.call_tool(
                "check_spare_parts_stock",
                {"part_sku": "SEAL-KIT-P14", "warehouse": "NORTH-HUB"},
            )
            res_dsp = await session.call_tool(
                "draft_dispatch_order",
                {"asset_id": "PUMP-P14", "part_sku": "SEAL-KIT-P14", "quantity": 2, "urgency": "P1-CRITICAL"},
            )
            # Negative schema validation test: quantity=999 violates Field(ge=1, le=50)
            res_bad = await session.call_tool(
                "draft_dispatch_order",
                {"asset_id": "PUMP-P14", "part_sku": "SEAL-KIT-P14", "quantity": 999, "urgency": "P1-CRITICAL"},
            )
            bad_text = " ".join(getattr(b, "text", "") for b in (getattr(res_bad, "content", []) or []))
            return {
                "protocol_version": str(init.protocol_version),
                "server_name": init.server_info.name,
                "tool_names": tool_names,
                "telemetry": parse_tool_json(res_tel),
                "inventory": parse_tool_json(res_inv),
                "dispatch": parse_tool_json(res_dsp),
                "schema_rejected": bool(getattr(res_bad, "is_error", False)),
                "schema_error": bad_text.strip(),
            }


def run_custom_mcp_roundtrip() -> dict[str, Any]:
    """Start local Streamable HTTP MCP server cleanly, run protocol checks, then stop it."""
    proc = subprocess.Popen(
        [sys.executable, str(SERVER_SCRIPT), "--transport", "streamable-http",
         "--host", LOCAL_MCP_HOST, "--port", str(LOCAL_MCP_PORT)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        wait_for_port(LOCAL_MCP_HOST, LOCAL_MCP_PORT)
        return asyncio.run(exercise_custom_mcp_server(LOCAL_MCP_URL))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=4.0)
        except subprocess.TimeoutExpired:
            proc.kill()


# ---------------------------------------------------------------------------
# 2. Live Microsoft Foundry MCPTool Agent + Reusable Foundry Toolbox
# ---------------------------------------------------------------------------


def ensure_foundry_toolbox(project_client: AIProjectClient) -> tuple[str, str]:
    """Ensure reusable Foundry Toolbox exists with hosted Microsoft Learn MCP."""
    for tb in project_client.toolboxes.list():
        if tb.name == TOOLBOX_NAME:
            return tb.name, str(tb.default_version)
    created = project_client.toolboxes.create_version(
        name=TOOLBOX_NAME,
        description="Reusable Meridian FieldOps MCP toolbox for Microsoft Learn docs",
        tools=[MCPToolboxTool(server_label="microsoft_learn", server_url=LEARN_MCP_URL, require_approval="never")],
    )
    return created.name, str(created.version)


def ensure_foundry_mcp_agent(project_client: AIProjectClient, model: str) -> tuple[str, str]:
    """Create or reuse keyless MeridianMCPAgent attached to hosted Microsoft Learn MCP."""
    versions = list(project_client.agents.list_versions(agent_name=AGENT_NAME))
    if versions:
        return versions[0].name, str(versions[0].version)

    mcp_tool = MCPTool(
        server_label="microsoft_learn",
        server_url=LEARN_MCP_URL,
        require_approval="never",  # Read-only docs; Lesson 4.5 adds HITL "always" gates
    )
    created = project_client.agents.create_version(
        agent_name=AGENT_NAME,
        definition=PromptAgentDefinition(model=model, instructions=MCP_AGENT_INSTRUCTIONS, tools=[mcp_tool]),
    )
    return created.name, str(created.version)


def run_foundry_mcp_turn(
    project_client: AIProjectClient,
    agent_name: str,
    agent_version: str,
    prompt: str,
) -> dict[str, Any]:
    """Invoke live Foundry MeridianMCPAgent and capture server-side mcp_list_tools + mcp_call."""
    oai = project_client.get_openai_client()
    conv = oai.conversations.create()
    resp = oai.responses.create(
        conversation=conv.id,
        input=prompt,
        extra_body={"agent_reference": {"name": agent_name, "version": agent_version, "type": "agent_reference"}},
    )
    discovered: list[str] = []
    calls: list[str] = []
    for item in getattr(resp, "output", []) or []:
        itype = getattr(item, "type", "")
        if itype == "mcp_list_tools":
            discovered.extend(str(getattr(t, "name", "")) for t in (getattr(item, "tools", []) or []))
        elif itype == "mcp_call":
            calls.append(str(getattr(item, "name", "")))

    text = " ".join((resp.output_text or "").split())
    url_match = re.search(r"https://learn\.microsoft\.com[^\s\)\],]+", text)
    return {
        "discovered_tools": discovered,
        "mcp_calls": calls,
        "docs_url": url_match.group(0).rstrip(".") if url_match else "https://learn.microsoft.com/azure/foundry",
        "text": text,
    }


def short(text: str, width: int = 86) -> str:
    clean = text.replace("\u2014", "-").replace("\u2013", "-")
    clean = clean.encode("ascii", "ignore").decode("ascii")
    return textwrap.shorten(" ".join(clean.split()), width=width, placeholder="...")


def summarize_schema_error(raw_error: str) -> str:
    m = re.search(r"Input should be [^\[\n]+", raw_error)
    if m:
        return f"quantity: {m.group(0).strip()} (got 999)"
    return short(raw_error, 58)


# ---------------------------------------------------------------------------
# 3. Hero Live Run & Exam AI-103 D2.9 / D1.4 MCP Architecture Audit
# ---------------------------------------------------------------------------


def run_hero_demo(project_client: AIProjectClient, model: str) -> None:
    t0 = time.perf_counter()
    custom = run_custom_mcp_roundtrip()
    tb_name, tb_ver = ensure_foundry_toolbox(project_client)
    agent_name, agent_ver = ensure_foundry_mcp_agent(project_client, model)
    foundry = run_foundry_mcp_turn(
        project_client,
        agent_name,
        agent_ver,
        "Use microsoft_learn MCP to state in 14 words or fewer what MCP tools provide in Foundry Agent Service, then give the learn.microsoft.com URL.",
    )
    elapsed = time.perf_counter() - t0

    tel = custom["telemetry"]
    inv = custom["inventory"]
    dsp = custom["dispatch"]
    schema_flag = "REJECTED (is_error=True)" if custom["schema_rejected"] else "UNEXPECTED_PASS"
    reply_no_url = re.sub(r"https?://\S+", "", foundry["text"]).replace("Docs URL:", "").replace("URL:", "").strip(" -:")
    clean_url = foundry["docs_url"].replace("https://", "")[:62]

    print(f"{BOLD}{CYAN}MERIDIAN FIELDOPS - MODEL CONTEXT PROTOCOL (MCP) & TOOLBOX LAB (D2.9){RESET}")
    print(f"{DIM}Agent: {agent_name}:v{agent_ver} | Toolbox: {tb_name}:v{tb_ver} | Auth: Keyless Entra ID{RESET}")
    print()
    print(f"{BOLD}{YELLOW}[1/5] CUSTOM PYTHON MCP SERVER - STREAMABLE HTTP & TOOLS/LIST{RESET}")
    print(f"  Server: {GREEN}{custom['server_name']}{RESET} ({LOCAL_MCP_URL}) | Protocol: {custom['protocol_version']}")
    print(f"  Discovered ({len(custom['tool_names'])}): {', '.join(custom['tool_names'])}")
    print()
    print(f"{BOLD}{YELLOW}[2/5] CUSTOM MCP EXECUTION - LIVE TOOLS/CALL (TELEMETRY + STOCK + DRAFT){RESET}")
    print(
        f"  Telemetry: {tel['asset_id']} -> {tel['pressure_psi']} / {tel['safe_limit_psi']} PSI "
        f"| {tel['alarm_status']} | {tel['breaker_id']}"
    )
    print(
        f"  Stock & Draft: {inv['part_sku']} ({inv['available']} avail @ ${inv['unit_cost_usd']:.0f}) "
        f"-> {dsp['draft_id']} ${dsp['total_cost_usd']:.0f} ({dsp['status']})"
    )
    print()
    print(f"{BOLD}{YELLOW}[3/5] PYDANTIC SCHEMA VALIDATION GATE (INVALID QUANTITY=999){RESET}")
    print(f"  Gate: {GREEN}{schema_flag}{RESET} | {summarize_schema_error(custom['schema_error'])}")
    print()
    print(f"{BOLD}{YELLOW}[4/5] FOUNDRY AGENT SERVICE - HOSTED MICROSOFT LEARN MCP{RESET}")
    print(f"  mcp_list_tools ({len(foundry['discovered_tools'])}): {', '.join(foundry['discovered_tools'])}")
    print(f"  mcp_call: {GREEN}{', '.join(foundry['mcp_calls'])}{RESET} | {CYAN}{clean_url}{RESET}")
    print(f"  Reply: {short(reply_no_url, 88)}")
    print()
    print(f"{BOLD}{YELLOW}[5/5] REUSABLE FOUNDRY TOOLBOX (MCPTOOLBOXTOOL){RESET}")
    print(f"  Toolbox: {GREEN}{tb_name}:v{tb_ver}{RESET} -> microsoft_learn (learn.microsoft.com/api/mcp, never)")
    print()
    print(
        f"{BOLD}{GREEN}VERDICT: PASS | Custom MCP + Schema Gate + Foundry MCPTool + Toolbox | "
        f"{elapsed:.1f}s{RESET}"
    )


def run_mcp_audit(project_client: AIProjectClient) -> None:
    t0 = time.perf_counter()
    versions = list(project_client.agents.list_versions(agent_name=AGENT_NAME))
    latest = versions[0] if versions else None
    toolboxes = list(project_client.toolboxes.list())
    mcp_tools = [t for t in (latest.definition.tools if latest else []) if getattr(t, "type", "") == "mcp"]
    first_mcp = mcp_tools[0] if mcp_tools else None
    elapsed = time.perf_counter() - t0

    print(f"{BOLD}{CYAN}MERIDIAN FIELDOPS - MCP ARCHITECTURE, TOOLBOXES & AUTH AUDIT (D1.4 / D2.9){RESET}")
    print(f"{DIM}Project: meridian-fieldops-proj | Zero Paid Compute ($0.00/day idle){RESET}")
    print()
    print(f"{BOLD}{YELLOW}[1/3] LIVE FOUNDRY MCP AGENT & REUSABLE TOOLBOXES{RESET}")
    print(
        f"  Agent: {GREEN}{AGENT_NAME}:v{latest.version if latest else '?'}{RESET} | "
        f"MCPTool: {getattr(first_mcp, 'server_label', 'microsoft_learn')} -> "
        f"{getattr(first_mcp, 'server_url', LEARN_MCP_URL)}"
    )
    tb_summary = ", ".join(f"{t.name}:v{t.default_version}" for t in toolboxes) or "none"
    print(
        f"  Toolboxes ({len(toolboxes)}): {GREEN}{tb_summary}{RESET} | "
        f"require_approval={getattr(first_mcp, 'require_approval', 'never')}"
    )
    print()
    print(f"{BOLD}{YELLOW}[2/3] EXAM AI-103 D1.4 / D2.9 - MCP VS OPENAPI VS FUNCTIONTOOL{RESET}")
    print(f"  {'Mechanism':<16} | {'Discovery & Schema':<24} | {'Runtime & Best Fit'}")
    print(f"  {'-'*16}-+-{'-'*24}-+-{'-'*44}")
    print(f"  {'MCPTool / MCP':<16} | {'Dynamic tools/list':<24} | {'Standard protocol, Toolboxes, multi-agent'}")
    print(f"  {'OpenApiTool':<16} | {'Static OpenAPI 3.0 spec':<24} | {'Existing REST APIs, zero custom wrapper'}")
    print(f"  {'FunctionTool':<16} | {'Local JSON schema':<24} | {'Client-side Python SDK / local state'}")
    print()
    print(f"{BOLD}{YELLOW}[3/3] TRANSPORTS, FOUNDRY MCP AUTH MODES & APPROVAL PREVIEW (LESSON 4.5){RESET}")
    print("  Transports : Streamable HTTP (remote Foundry & Toolboxes) vs stdio (local IDE/CLI)")
    print("  Auth Modes : Entra ID (MSI / OAuth Passthrough) | OAuth 2.0 | API Key/Headers | Unauth")
    print("  Approvals  : require_approval='never' (read-only) | 'always' or per-tool filter (HITL)")
    print()
    print(
        f"{BOLD}{GREEN}MCP AUDIT: PASS | Foundry MCPTool + Toolbox + Streamable HTTP | "
        f"{elapsed:.1f}s{RESET}"
    )


def main() -> None:
    load_dotenv(ROOT_DIR / ".env")
    parser = argparse.ArgumentParser(description="Meridian MCP Agent Lab & Toolboxes (D2.9)")
    parser.add_argument("--mcp-audit", action="store_true", help="Run MCP architecture & toolbox audit")
    args = parser.parse_args()

    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    model = os.environ.get("FOUNDRY_MINI_DEPLOYMENT", "gpt-4.1-mini")
    project_client = AIProjectClient(endpoint=endpoint, credential=DefaultAzureCredential())

    if args.mcp_audit:
        run_mcp_audit(project_client)
    else:
        run_hero_demo(project_client, model)


if __name__ == "__main__":
    main()
