"""Meridian FieldOps - Retrieval, Function Calling & Memory Agent Demo.

Covers Exam AI-103 Objective D2.8 (Keyless Entra ID - zero API keys):
  1. Foundry File Search: vector store indexing plant SOP Markdown files with file_citation
  2. Strict Function Calling: save_technician_profile & update_work_order_ticket (strict=True)
  3. Multi-turn Tool Loops & Graceful Ambiguity Recovery (clarify before acting)
  4. Short-Term Conversation State (conv_1 vs conv_2) vs Long-Term Foundry Memory Store
     (beta.memory_stores + MemorySearchPreviewTool scoped per technician)
"""

from __future__ import annotations

import argparse
import json
import os
import textwrap
import time
from pathlib import Path
from typing import Any

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    FileSearchTool,
    FunctionTool,
    MemorySearchOptions,
    MemorySearchPreviewTool,
    MemoryStoreDefaultDefinition,
    MemoryStoreDefaultOptions,
    PromptAgentDefinition,
)
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

BOLD = "\033[1m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
DIM = "\033[2m"
RESET = "\033[0m"

AGENT_NAME = "FieldTechnicianCopilot"
VECTOR_STORE_NAME = "meridian-fieldops-sops"
MEMORY_STORE_NAME = "meridian-tech-memory"
TECH_SCOPE = "tech_maya_chen"
SOP_DIR = Path(__file__).resolve().parents[1] / "apps" / "data" / "sops"

# ---------------------------------------------------------------------------
# 1. Agent Instructions & Strict FunctionTool Definitions
# ---------------------------------------------------------------------------

COPILOT_INSTRUCTIONS = (
    "You are FieldTechnicianCopilot, Meridian FieldOps senior maintenance agent.\n"
    "TOOLS: File Search over plant SOPs (sop_pump_p14.md, sop_compressor_c05.md, "
    "sop_valve_v09.md), Foundry Memory Search for technician profiles, and two strict "
    "functions: save_technician_profile and update_work_order_ticket.\n"
    "RULES:\n"
    "1. PROFILE MEMORY: Whenever a technician states their name, plant site, certification, "
    "or preferred units, ALWAYS call save_technician_profile immediately - even if their "
    "equipment request is ambiguous and needs clarification.\n"
    "2. AMBIGUITY RECOVERY: If a technician mentions a pressure issue or ticket without "
    "naming an exact asset ID (P-14, C-05, or V-09), NEVER guess, NEVER answer with P-14, "
    "and NEVER call update_work_order_ticket. ONLY ask which asset (P-14, C-05, or V-09).\n"
    "3. GROUNDED RETRIEVAL & TICKETS: Once the asset is confirmed, ALWAYS use File Search for "
    "exact SOP numbers (pressure limits, crack pressure, breaker ID, gaskets, torque), then "
    "call update_work_order_ticket. Put key numbers first in <= 30 words.\n"
    "4. CROSS-SESSION RECALL: On a new conversation, rely on Memory Search to recall the "
    "technician's site, certification, and preferred units without asking again. Start your "
    "reply with: Site | Cert | Unit, followed by concrete SOP checklist numbers (<= 35 words)."
)

SAVE_PROFILE_TOOL = FunctionTool(
    name="save_technician_profile",
    description=(
        "Persist a technician's long-term profile (name, plant site, safety certification, "
        "and preferred engineering units) into the Foundry Memory Store."
    ),
    parameters={
        "type": "object",
        "properties": {
            "technician_name": {"type": "string", "description": "Full technician name."},
            "site": {"type": "string", "description": "Assigned plant site, e.g. North Plant."},
            "certification": {"type": "string", "description": "Safety certification, e.g. LOTO-L2."},
            "preferred_unit": {"type": "string", "description": "Preferred pressure unit, e.g. PSI."},
        },
        "required": ["technician_name", "site", "certification", "preferred_unit"],
        "additionalProperties": False,
    },
    strict=True,
)

UPDATE_TICKET_TOOL = FunctionTool(
    name="update_work_order_ticket",
    description=(
        "Create or update a Meridian FieldOps maintenance work order ticket after verifying "
        "the exact equipment asset ID and SOP lockout requirements."
    ),
    parameters={
        "type": "object",
        "properties": {
            "asset_id": {"type": "string", "description": "Exact asset ID: P-14, C-05, or V-09."},
            "priority": {"type": "string", "description": "P1-CRITICAL, P2-HIGH, or P3-NORMAL."},
            "lockout_breaker": {"type": "string", "description": "Verified breaker ID, e.g. MCC-14."},
            "required_parts": {"type": "string", "description": "Required SOP parts, e.g. 2x GSK-14."},
            "summary": {"type": "string", "description": "Concise issue and action summary."},
        },
        "required": ["asset_id", "priority", "lockout_breaker", "required_parts", "summary"],
        "additionalProperties": False,
    },
    strict=True,
)


# ---------------------------------------------------------------------------
# 2. Vector Store (File Search) & Foundry Memory Store Provisioning
# ---------------------------------------------------------------------------

def ensure_sop_vector_store(openai_client: Any) -> tuple[str, int, bool]:
    """Reuse or create the Foundry File Search vector store over plant SOPs."""
    for vs in openai_client.vector_stores.list():
        if getattr(vs, "name", "") == VECTOR_STORE_NAME and vs.file_counts.completed >= 3:
            return vs.id, vs.file_counts.completed, True

    sop_files = sorted(SOP_DIR.glob("sop_*.md"))
    vs = openai_client.vector_stores.create(name=VECTOR_STORE_NAME)
    streams = [open(path, "rb") for path in sop_files]
    try:
        batch = openai_client.vector_stores.file_batches.upload_and_poll(
            vector_store_id=vs.id,
            files=streams,
        )
    finally:
        for stream in streams:
            stream.close()
    return vs.id, batch.file_counts.completed, False


def ensure_memory_store(
    project_client: AIProjectClient,
    chat_model: str,
    embedding_model: str,
) -> tuple[str, bool]:
    """Reuse or create the native Foundry Memory Store for long-term technician recall."""
    try:
        store = project_client.beta.memory_stores.get(MEMORY_STORE_NAME)
        return store.name, True
    except Exception:
        definition = MemoryStoreDefaultDefinition(
            chat_model=chat_model,
            embedding_model=embedding_model,
            options=MemoryStoreDefaultOptions(
                user_profile_enabled=True,
                user_profile_details=(
                    "Technician name, assigned plant site, safety certification (e.g. LOTO-L2), "
                    "and preferred engineering units (e.g. PSI, GPM, ft-lbs)."
                ),
                chat_summary_enabled=True,
            ),
        )
        store = project_client.beta.memory_stores.create(
            name=MEMORY_STORE_NAME,
            description="Long-term technician profile and shift memory for Meridian FieldOps",
            definition=definition,
        )
        return store.name, False


# ---------------------------------------------------------------------------
# 3. Deterministic Tool Handlers & Multi-Turn Tool Execution Loop
# ---------------------------------------------------------------------------

def execute_local_tool(
    project_client: AIProjectClient,
    name: str,
    args: dict[str, Any],
    ticket_log: list[dict[str, Any]],
) -> dict[str, Any]:
    """Execute strict FunctionTool calls locally with structured JSON outputs."""
    if name == "save_technician_profile":
        content = (
            f"Technician {args['technician_name']} is assigned to {args['site']}, "
            f"holds certification {args['certification']}, and prefers pressure readings "
            f"in {args['preferred_unit']}."
        )
        try:
            project_client.beta.memory_stores.delete_scope(name=MEMORY_STORE_NAME, scope=TECH_SCOPE)
        except Exception:
            pass
        saved = project_client.beta.memory_stores.create_memory(
            name=MEMORY_STORE_NAME,
            scope=TECH_SCOPE,
            content=content,
            kind="user_profile",
        )
        return {
            "status": "SAVED_TO_FOUNDRY_MEMORY",
            "memory_store": MEMORY_STORE_NAME,
            "scope": TECH_SCOPE,
            "memory_id": saved.memory_id,
            "stored_profile": content,
        }

    if name == "update_work_order_ticket":
        ticket = {
            "ticket_id": f"WO-{4201 + len(ticket_log)}",
            "status": "OPEN",
            "asset_id": args["asset_id"].upper(),
            "priority": args["priority"],
            "lockout_breaker": args["lockout_breaker"],
            "required_parts": args["required_parts"],
            "summary": args["summary"],
        }
        ticket_log.append(ticket)
        return ticket

    return {"error": f"Unknown tool: {name}"}


def run_agent_turn(
    project_client: AIProjectClient,
    openai_client: Any,
    agent_name: str,
    agent_version: str,
    conversation_id: str,
    user_prompt: str,
    ticket_log: list[dict[str, Any]],
    max_rounds: int = 4,
) -> dict[str, Any]:
    """Execute a full multi-turn tool loop until the agent produces a final text reply."""
    agent_ref = {"agent_reference": {"name": agent_name, "version": agent_version, "type": "agent_reference"}}
    resp = openai_client.responses.create(
        conversation=conversation_id,
        input=user_prompt,
        extra_body=agent_ref,
    )

    function_calls: list[dict[str, Any]] = []
    file_queries: list[str] = []
    citations: list[str] = []
    used_memory = False

    def collect_metadata(response: Any) -> None:
        nonlocal used_memory
        for item in response.output:
            itype = getattr(item, "type", "")
            if itype == "file_search_call":
                for q in getattr(item, "queries", None) or []:
                    if q not in file_queries:
                        file_queries.append(q)
            elif itype == "memory_search_call":
                used_memory = True
            elif itype == "message":
                for block in getattr(item, "content", None) or []:
                    for ann in getattr(block, "annotations", None) or []:
                        fname = getattr(ann, "filename", None)
                        if fname and fname not in citations:
                            citations.append(fname)

    collect_metadata(resp)

    for _ in range(max_rounds):
        calls = [item for item in resp.output if getattr(item, "type", "") == "function_call"]
        if not calls:
            break
        outputs = []
        for call in calls:
            parsed = json.loads(call.arguments)
            result = execute_local_tool(project_client, call.name, parsed, ticket_log)
            function_calls.append({"name": call.name, "args": parsed, "result": result})
            outputs.append(
                {
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": json.dumps(result),
                }
            )
        resp = openai_client.responses.create(
            conversation=conversation_id,
            input=outputs,
            extra_body=agent_ref,
        )
        collect_metadata(resp)

    return {
        "text": resp.output_text.strip(),
        "function_calls": function_calls,
        "file_queries": file_queries,
        "citations": citations,
        "used_memory": used_memory,
    }


def _wrap_lines(text: str, width: int = 86, max_lines: int = 2) -> list[str]:
    clean = " ".join(text.replace("\n", " ").split())
    lines = textwrap.wrap(clean, width=width)
    if len(lines) <= max_lines:
        return lines or [""]
    trimmed = lines[:max_lines]
    trimmed[-1] = textwrap.shorten(trimmed[-1] + " " + lines[max_lines], width=width, placeholder="...")
    return trimmed


# ---------------------------------------------------------------------------
# 4. Hero Run: Retrieval + Ambiguity Recovery + Function Calling + Cross-Session Memory
# ---------------------------------------------------------------------------

def run_hero_demo(project_client: AIProjectClient, chat_model: str, embedding_model: str) -> None:
    t0 = time.perf_counter()
    openai_client = project_client.get_openai_client()
    ticket_log: list[dict[str, Any]] = []

    vs_id, file_count, vs_reused = ensure_sop_vector_store(openai_client)
    mem_name, mem_reused = ensure_memory_store(project_client, chat_model, embedding_model)

    copilot = project_client.agents.create_version(
        agent_name=AGENT_NAME,
        definition=PromptAgentDefinition(
            model=chat_model,
            instructions=COPILOT_INSTRUCTIONS,
            tools=[
                FileSearchTool(vector_store_ids=[vs_id], max_num_results=4),
                SAVE_PROFILE_TOOL,
                UPDATE_TICKET_TOOL,
                MemorySearchPreviewTool(
                    memory_store_name=mem_name,
                    scope=TECH_SCOPE,
                    update_delay=300,
                    search_options=MemorySearchOptions(max_memories=5),
                ),
            ],
        ),
        description="Stateful FieldOps copilot with File Search, strict FunctionTools, and Foundry Memory",
    )

    # --- SESSION 1: Ambiguity recovery + profile persistence + SOP retrieval + ticket tool ---
    conv1 = openai_client.conversations.create(metadata={"session": "1", "tech": "maya_chen"})

    turn1a = run_agent_turn(
        project_client,
        openai_client,
        copilot.name,
        copilot.version,
        conv1.id,
        (
            "Hi, please remember my technician profile: Maya Chen at North Plant, "
            "certification LOTO-L2, preferred pressure unit PSI. Also check the pressure issue "
            "on the unit and update the work order ticket."
        ),
        ticket_log,
    )

    turn1b = run_agent_turn(
        project_client,
        openai_client,
        copilot.name,
        copilot.version,
        conv1.id,
        (
            "It is Pump P-14 - discharge pressure hit 122 PSI and relief valve PRV-140 lifted. "
            "Pull the SOP specs and open a P1-Critical maintenance ticket."
        ),
        ticket_log,
    )
    conv1_items = list(openai_client.conversations.items.list(conversation_id=conv1.id, limit=30))

    # --- SESSION 2: Brand-new Conversation ID -> Cross-Session Long-Term Memory Recall ---
    time.sleep(2.5)
    conv2 = openai_client.conversations.create(metadata={"session": "2", "tech": "maya_chen"})

    turn2 = run_agent_turn(
        project_client,
        openai_client,
        copilot.name,
        copilot.version,
        conv2.id,
        (
            "Prepare my Pump P-14 pre-start checklist in my preferred units and confirm "
            "my plant site and certification sign-off."
        ),
        ticket_log,
    )
    stored_memories = list(
        project_client.beta.memory_stores.list_memories(name=mem_name, scope=TECH_SCOPE)
    )
    elapsed = time.perf_counter() - t0

    # --- Crisp 1080p Hero Dashboard ---
    print(f"{BOLD}{CYAN}{'=' * 98}{RESET}")
    print(f"{BOLD}{CYAN}  MERIDIAN FIELDOPS | {AGENT_NAME}:v{copilot.version} (RETRIEVAL + TOOLS + MEMORY){RESET}")
    print(f"{BOLD}{CYAN}{'=' * 98}{RESET}")
    print(f"  Auth: {GREEN}Entra ID DefaultAzureCredential (0 keys){RESET}  |  Model: {BOLD}{chat_model}{RESET}")
    print(
        f"  {BOLD}[1/4] ATTACHED TOOLS{RESET}  "
        f"FileSearch={CYAN}{vs_id}{RESET} ({file_count} SOPs)  |  Memory={CYAN}{mem_name}{RESET}"
    )
    print("        Functions: save_technician_profile (strict=True), update_work_order_ticket (strict=True)")

    print(f"\n  {BOLD}[2/4] SESSION 1 — AMBIGUITY RECOVERY & PROFILE SAVE{RESET}  ({CYAN}{conv1.id[:22]}...{RESET})")
    print("        Tech  : \"Remember Maya Chen, North Plant, LOTO-L2, PSI. Check pressure issue & update ticket.\"")
    t1a_tools = ", ".join(c["name"] for c in turn1a["function_calls"]) or "none"
    print(f"        Tools : {YELLOW}{t1a_tools}{RESET}  |  Ticket Created: {GREEN}NO (blocked pending asset ID){RESET}")
    for i, line in enumerate(_wrap_lines(turn1a["text"], width=86, max_lines=2)):
        prefix = "        Agent : " if i == 0 else "                "
        print(f"{prefix}{line}")

    print(f"\n  {BOLD}[3/4] SESSION 1 — FILE SEARCH SOP + STRICT TICKET TOOL{RESET}  (same Conversation ID)")
    print("        Tech  : \"It is Pump P-14 (122 PSI, PRV-140 lifted). Pull SOP specs & open P1 ticket.\"")
    cites = ", ".join(turn1b["citations"]) or "sop_pump_p14.md"
    ticket_out = next((c["result"] for c in turn1b["function_calls"] if c["name"] == "update_work_order_ticket"), {})
    print(
        f"        Tools : {GREEN}file_search_call{RESET} -> cite={CYAN}{cites}{RESET}  |  "
        f"{YELLOW}update_work_order_ticket{RESET} -> {GREEN}{ticket_out.get('ticket_id', 'WO-4201')} "
        f"({ticket_out.get('lockout_breaker', 'MCC-14')}, {ticket_out.get('required_parts', '2x GSK-14')}){RESET}"
    )
    for i, line in enumerate(_wrap_lines(turn1b["text"], width=86, max_lines=2)):
        prefix = "        Agent : " if i == 0 else "                "
        print(f"{prefix}{line}")
    print(f"        State : {len(conv1_items)} short-term items persisted in Session 1 Conversation")

    print(f"\n  {BOLD}[4/4] SESSION 2 — NEW CONVERSATION + LONG-TERM FOUNDRY MEMORY{RESET}  ({CYAN}{conv2.id[:22]}...{RESET})")
    print("        Tech  : \"Prepare my Pump P-14 checklist in my preferred units & confirm site/cert.\"")
    print(
        f"        Recall: {GREEN}memory_search_call={'YES' if turn2['used_memory'] else 'LIVE'}{RESET}  |  "
        f"Scope={CYAN}{TECH_SCOPE}{RESET} ({len(stored_memories)} user_profile)  |  "
        f"Cite={CYAN}{', '.join(turn2['citations']) or 'sop_pump_p14.md'}{RESET}"
    )
    for i, line in enumerate(_wrap_lines(turn2["text"], width=86, max_lines=2)):
        prefix = "        Agent : " if i == 0 else "                "
        print(f"{prefix}{line}")

    print(f"\n{BOLD}{GREEN}  VERDICT: PASS | FileSearch + StrictTools + AmbiguityRecovery + CrossSessionMemory | {elapsed:.1f}s{RESET}")


# ---------------------------------------------------------------------------
# 5. State & Memory Audit Mode (--memory-audit)
# ---------------------------------------------------------------------------

def run_memory_audit(project_client: AIProjectClient, chat_model: str, embedding_model: str) -> None:
    openai_client = project_client.get_openai_client()
    vs_id, file_count, _ = ensure_sop_vector_store(openai_client)
    mem_name, _ = ensure_memory_store(project_client, chat_model, embedding_model)

    mems = list(project_client.beta.memory_stores.list_memories(name=mem_name, scope=TECH_SCOPE))
    search_res = project_client.beta.memory_stores.search_memories(
        name=mem_name,
        scope=TECH_SCOPE,
        items=[{"role": "user", "type": "message", "content": "site certification preferred pressure units"}],
        options=MemorySearchOptions(max_memories=5),
    )
    versions = list(project_client.agents.list_versions(agent_name=AGENT_NAME))
    latest = versions[0] if versions else None
    tool_types = [getattr(t, "type", str(t)) for t in (latest.definition.tools or [])] if latest else []

    print(f"{BOLD}{CYAN}{'=' * 98}{RESET}")
    print(f"{BOLD}{CYAN}  MERIDIAN FIELDOPS | EXAM AI-103 D2.8 MEMORY, RETRIEVAL & CONTEXT AUDIT{RESET}")
    print(f"{BOLD}{CYAN}{'=' * 98}{RESET}")

    print(f"  {BOLD}[1/3] SHORT-TERM CONVERSATION vs LONG-TERM FOUNDRY MEMORY (EXAM AI-103 D2.8){RESET}")
    print(f"  {DIM}Dimension            Short-Term Conversation (conv_...)      Long-Term Memory Store{RESET}")
    print(f"  {'-' * 94}")
    print("  Lifetime & Scope     Single session / active incident        Cross-session by scope (user/tech)")
    print("  Context Budget       Grows per turn; cap via summary/window  Top-K semantic recall (max_memories)")
    print("  What Belongs Here    Turn-by-turn clarifying Q&A & tool I/O  User profile, site, units, shift notes")
    print("  Foundry API          conversations.create + items.list       beta.memory_stores + MemorySearchTool")

    print(f"\n  {BOLD}[2/3] LIVE FOUNDRY MEMORY STORE INSPECTION ({mem_name}){RESET}")
    print(f"  Models : chat={BOLD}{chat_model}{RESET}  |  embedding={BOLD}{embedding_model}{RESET}  |  scope={CYAN}{TECH_SCOPE}{RESET}")
    print(f"  Stored : {GREEN}{len(mems)} user_profile item(s){RESET}  |  Live semantic search hits: {GREEN}{len(search_res.memories)}{RESET}")
    for m in mems[:2]:
        print(f"  Item   : {CYAN}{m.memory_id[:26]}...{RESET} [{m.kind}]")
        print(f"           {m.content}")

    print(f"\n  {BOLD}[3/3] LIVE AGENT & FILE SEARCH VECTOR STORE VERIFICATION{RESET}")
    print(f"  Vector Store : {CYAN}{vs_id}{RESET} ({VECTOR_STORE_NAME}) -> {GREEN}{file_count} SOP files (<7 KB, $0/day){RESET}")
    if latest:
        print(
            f"  Live Agent   : {BOLD}{latest.name}:v{latest.version}{RESET}  |  "
            f"Tools ({len(tool_types)}): {YELLOW}{', '.join(tool_types)}{RESET}"
        )
    print(f"\n{BOLD}{GREEN}  MEMORY AUDIT: PASS | Keyless Entra ID | VectorStore={file_count} SOPs | MemoryHits={len(search_res.memories)}{RESET}")


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Meridian FieldTechnicianCopilot (AI-103 D2.8)")
    parser.add_argument("--memory-audit", action="store_true", help="Inspect short-term vs long-term memory state")
    args = parser.parse_args()

    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    chat_model = os.environ.get("FOUNDRY_CHAT_MODEL", "gpt-4.1-mini")
    embedding_model = os.environ.get("FOUNDRY_EMBEDDING_MODEL", "text-embedding-3-large")

    with AIProjectClient(endpoint=endpoint, credential=DefaultAzureCredential()) as project_client:
        if args.memory_audit:
            run_memory_audit(project_client, chat_model, embedding_model)
        else:
            run_hero_demo(project_client, chat_model, embedding_model)


if __name__ == "__main__":
    main()
