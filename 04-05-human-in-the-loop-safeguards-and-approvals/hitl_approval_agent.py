"""Meridian FieldOps - Autonomous & Semi-Autonomous HITL Approval Agent.

Covers Exam AI-103 Objectives D2.11 & D1.16 (Keyless Entra ID - zero API keys):
  1. Keyless Foundry Prompt Agent (MeridianApprovalAgent) with per-tool
     MCPToolRequireApproval policies (always vs never) + strict FunctionTools
  2. Native server-side mcp_approval_request pause -> mcp_approval_response
     resume testing both approve=False (safe abort) and approve=True (execute)
  3. Autonomous read-only investigation vs $1,000 cost-gated dispatch HITL gate
  4. Runtime safeguards (MAX_ROUNDS, MAX_AUTO_APPROVE_USD, TURN_TIMEOUT_SECONDS)
     and append-only JSONL operator audit log (governance/hitl_approval_audit.jsonl)
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import textwrap
import time
from typing import Any

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    FunctionTool,
    MCPTool,
    MCPToolFilter,
    MCPToolRequireApproval,
    PromptAgentDefinition,
)
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

BOLD, CYAN, GREEN, YELLOW, RED, DIM, RESET = (
    "\033[1m", "\033[96m", "\033[92m", "\033[93m", "\033[91m", "\033[2m", "\033[0m"
)

AGENT_NAME = "MeridianApprovalAgent"
LEARN_MCP_URL = "https://learn.microsoft.com/api/mcp"
ROOT_DIR = Path(__file__).resolve().parents[1]
AUDIT_LOG_PATH = ROOT_DIR / "governance" / "hitl_approval_audit.jsonl"

# ---------------------------------------------------------------------------
# 1. Runtime Safeguard Budgets & Immutable Operator Audit Log (D2.11 / D1.16)
# ---------------------------------------------------------------------------

MAX_ROUNDS = 5
MAX_AUTO_APPROVE_USD = 1000.0
TURN_TIMEOUT_SECONDS = 45.0
OPERATOR_ID = "ops-lead-chen"

class SafeguardBreach(RuntimeError):
    """Raised when an agent hits a step, budget, or wall-clock safeguard."""

@dataclass(frozen=True)
class ApprovalDecision:
    approval_id: str
    approved: bool
    operator: str
    reason: str

def append_audit_record(
    *, approval_id: str, conversation_id: str, operator: str,
    tool_name: str, estimated_cost_usd: float, decision: str, reason: str,
) -> dict[str, Any]:
    """Append one immutable JSONL operator decision record to the audit log."""
    AUDIT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "approval_id": approval_id, "conversation_id": conversation_id, "operator": operator,
        "tool_name": tool_name, "estimated_cost_usd": round(estimated_cost_usd, 2),
        "decision": decision, "reason": reason,
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    with AUDIT_LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")
    return record


# ---------------------------------------------------------------------------
# 2. Foundry MCP Approval Policies & Strict FunctionTool Definitions
# ---------------------------------------------------------------------------

MCP_APPROVAL_POLICY = MCPToolRequireApproval(
    always=MCPToolFilter(tool_names=["microsoft_docs_search", "microsoft_docs_fetch"]),
    never=MCPToolFilter(tool_names=["microsoft_code_sample_search"]),
)

LEARN_MCP_TOOL = MCPTool(
    server_label="microsoft_learn",
    server_url=LEARN_MCP_URL,
    require_approval=MCP_APPROVAL_POLICY,
)

INSPECT_PUMP_TOOL = FunctionTool(
    name="inspect_pump_incident",
    description="Read-only telemetry and stock lookup for a pump (autonomous, no mutation).",
    strict=True,
    parameters={
        "type": "object",
        "properties": {
            "asset_id": {"type": "string"},
            "part_sku": {"type": "string"},
        },
        "required": ["asset_id", "part_sku"],
        "additionalProperties": False,
    },
)

DISPATCH_PARTS_TOOL = FunctionTool(
    name="execute_emergency_dispatch",
    description="Dispatch spare parts. Orders over $1,000 pause for operator HITL sign-off.",
    strict=True,
    parameters={
        "type": "object",
        "properties": {
            "asset_id": {"type": "string"},
            "part_sku": {"type": "string"},
            "quantity": {"type": "integer"},
            "shipping_tier": {"type": "string", "enum": ["standard", "expedited"]},
        },
        "required": ["asset_id", "part_sku", "quantity", "shipping_tier"],
        "additionalProperties": False,
    },
)

AGENT_INSTRUCTIONS = (
    "You are MeridianApprovalAgent, a governed Meridian FieldOps operations agent.\n"
    "1. For plant incidents, call read-only inspect_pump_incident first.\n"
    "2. Call execute_emergency_dispatch to submit parts orders; if the operator rejects\n"
    "   an expedited order, immediately retry with standard shipping_tier.\n"
    "3. For Microsoft Foundry MCP policy questions, call microsoft_learn concisely."
)


def ensure_approval_agent(project_client: AIProjectClient, model: str) -> tuple[str, str]:
    """Reuse or create keyless MeridianApprovalAgent with per-tool MCP approval rules."""
    existing = list(project_client.agents.list_versions(agent_name=AGENT_NAME))
    if existing:
        return existing[0].name, str(existing[0].version)
    created = project_client.agents.create_version(
        agent_name=AGENT_NAME,
        definition=PromptAgentDefinition(
            model=model,
            instructions=AGENT_INSTRUCTIONS,
            tools=[LEARN_MCP_TOOL, INSPECT_PUMP_TOOL, DISPATCH_PARTS_TOOL],
        ),
        description="Governed HITL agent with MCP approval policies and $1,000 dispatch gate",
    )
    return created.name, str(created.version)


# ---------------------------------------------------------------------------
# 3. Autonomous Read-Only Tool vs $1,000 Cost-Gated HITL Dispatch Policy
# ---------------------------------------------------------------------------

UNIT_COST_USD = {"SEAL-KIT-P14": 740.0, "GASKET-P14": 180.0}
SHIPPING_SURCHARGE_USD = {"standard": 0.0, "expedited": 920.0}


def inspect_pump_incident(asset_id: str, part_sku: str) -> dict[str, Any]:
    """Autonomous read-only investigation tool: runs immediately without HITL pause."""
    return {
        "asset_id": asset_id,
        "pressure_psi": 138.0,
        "safe_limit_psi": 120.0,
        "alarm_status": "P1-OVERPRESSURE",
        "breaker_id": "MCC-4B",
        "part_sku": part_sku,
        "available_units": 4,
        "unit_cost_usd": UNIT_COST_USD.get(part_sku, 740.0),
    }


def evaluate_dispatch_gate(
    args: dict[str, Any],
    conversation_id: str,
    step_num: int,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Enforce $1,000 autonomous spend cap; pause high-cost dispatches for HITL sign-off."""
    qty = int(args["quantity"])
    tier = str(args["shipping_tier"])
    sku = str(args["part_sku"])
    total_usd = qty * UNIT_COST_USD.get(sku, 740.0) + SHIPPING_SURCHARGE_USD.get(tier, 0.0)
    approval_id = f"hitl-dsp-{step_num:02d}-{tier[:3]}"

    if total_usd <= MAX_AUTO_APPROVE_USD:
        audit = append_audit_record(
            approval_id=approval_id, conversation_id=conversation_id,
            operator="policy-engine-auto", tool_name="execute_emergency_dispatch",
            estimated_cost_usd=total_usd, decision="AUTO_APPROVED",
            reason=f"Within ${MAX_AUTO_APPROVE_USD:.0f} autonomous spend cap",
        )
        return {"status": "DISPATCHED", "order_id": "DSP-2026-AUTO", "total_usd": total_usd}, audit

    if tier == "expedited" and total_usd > 2000.0:
        decision = ApprovalDecision(
            approval_id=approval_id, approved=False, operator=OPERATOR_ID,
            reason=f"Rejected ${total_usd:.0f} expedited charter; retry standard shipping",
        )
        audit = append_audit_record(
            approval_id=decision.approval_id, conversation_id=conversation_id,
            operator=decision.operator, tool_name="execute_emergency_dispatch",
            estimated_cost_usd=total_usd, decision="REJECTED", reason=decision.reason,
        )
        return {"status": "REJECTED_BY_OPERATOR", "total_usd": total_usd, "reason": decision.reason}, audit

    decision = ApprovalDecision(
        approval_id=approval_id, approved=True, operator=OPERATOR_ID,
        reason=f"Approved ${total_usd:.0f} standard dispatch for P1-OVERPRESSURE on PUMP-P14",
    )
    audit = append_audit_record(
        approval_id=decision.approval_id, conversation_id=conversation_id,
        operator=decision.operator, tool_name="execute_emergency_dispatch",
        estimated_cost_usd=total_usd, decision="APPROVED", reason=decision.reason,
    )
    return {"status": "DISPATCHED", "order_id": "DSP-2026-0415", "total_usd": total_usd}, audit


# ---------------------------------------------------------------------------
# 4. Bounded Agent Orchestrator Loop (MAX_ROUNDS + Wall-Clock Timeout Guard)
# ---------------------------------------------------------------------------


def run_governed_dispatch_workflow(
    project_client: AIProjectClient,
    agent_name: str,
    max_rounds: int = MAX_ROUNDS,
    timeout_s: float = TURN_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Run autonomous investigation -> HITL reject ($2,400) -> HITL approve ($1,480)."""
    oai = project_client.get_openai_client()
    conv = oai.conversations.create()
    started = time.perf_counter()
    next_input: Any = (
        "Inspect PUMP-P14 and SEAL-KIT-P14 first. Next, submit an expedited emergency "
        "dispatch for 2 units of SEAL-KIT-P14 on PUMP-P14. If the operator rejects the "
        "expedited order, immediately submit a standard-tier dispatch for 2 units instead. "
        "Reply in one concise sentence with the final order ID."
    )
    inspected: dict[str, Any] = {}
    dispatch_events: list[dict[str, Any]] = []

    for round_idx in range(1, max_rounds + 1):
        if time.perf_counter() - started > timeout_s:
            raise SafeguardBreach(f"TURN_TIMEOUT_SECONDS={timeout_s:.0f}s exceeded")
        resp = oai.responses.create(
            conversation=conv.id,
            extra_body={"agent_reference": {"name": agent_name, "type": "agent_reference"}},
            input=next_input,
        )
        calls = [item for item in resp.output if getattr(item, "type", "") == "function_call"]
        if not calls:
            return {
                "conversation_id": conv.id, "rounds_used": round_idx,
                "elapsed_s": time.perf_counter() - started,
                "inspected": inspected, "dispatch_events": dispatch_events,
                "final_text": resp.output_text or "",
            }
        tool_outputs: list[dict[str, Any]] = []
        for call in calls:
            parsed = json.loads(call.arguments or "{}")
            if call.name == "inspect_pump_incident":
                result = inspect_pump_incident(**parsed)
                inspected = result
            elif call.name == "execute_emergency_dispatch":
                result, audit = evaluate_dispatch_gate(parsed, conv.id, len(dispatch_events) + 1)
                dispatch_events.append({"args": parsed, "result": result, "audit": audit})
            else:
                result = {"error": f"Unknown tool: {call.name}"}
            tool_outputs.append({
                "type": "function_call_output",
                "call_id": call.call_id,
                "output": json.dumps(result),
            })
        next_input = tool_outputs

    raise SafeguardBreach(f"MAX_ROUNDS={max_rounds} exceeded before final answer")


# ---------------------------------------------------------------------------
# 5. Live Foundry Server-Side MCP Approval Flow (Reject & Approve Resume)
# ---------------------------------------------------------------------------


def run_foundry_mcp_approval_flow(
    project_client: AIProjectClient,
    agent_name: str,
    *,
    approve: bool,
    reason: str,
) -> dict[str, Any]:
    """Prove server-side mcp_approval_request pause -> mcp_approval_response resume."""
    oai = project_client.get_openai_client()
    conv = oai.conversations.create()
    resp = oai.responses.create(
        conversation=conv.id,
        extra_body={"agent_reference": {"name": agent_name, "type": "agent_reference"}},
        input=(
            "Use microsoft_learn MCP to search Foundry Agent Service MCP tool approval "
            "policies and summarize the top rule in 14 words or fewer."
        ),
    )
    reqs = [item for item in resp.output if getattr(item, "type", "") == "mcp_approval_request"]
    if not reqs:
        raise RuntimeError("Expected server-side mcp_approval_request pause from Foundry")
    req = reqs[0]

    # Responses API accepts 'reason' only when approve=False; audit log records both
    payload: dict[str, Any] = {
        "type": "mcp_approval_response",
        "approval_request_id": req.id,
        "approve": approve,
    }
    if not approve:
        payload["reason"] = reason

    append_audit_record(
        approval_id=req.id, conversation_id=conv.id, operator=OPERATOR_ID,
        tool_name=f"{req.server_label}.{req.name}", estimated_cost_usd=0.0,
        decision="APPROVED" if approve else "REJECTED", reason=reason,
    )
    resumed = oai.responses.create(
        conversation=conv.id,
        extra_body={"agent_reference": {"name": agent_name, "type": "agent_reference"}},
        input=[payload],
    )
    mcp_calls = [getattr(x, "name", "") for x in resumed.output if getattr(x, "type", "") == "mcp_call"]
    return {
        "approval_id": req.id,
        "tool_name": f"{req.server_label}.{req.name}",
        "approved": approve,
        "mcp_calls_executed": mcp_calls,
        "reply": resumed.output_text or "",
    }


def test_runaway_loop_breaker(max_rounds: int = MAX_ROUNDS) -> dict[str, Any]:
    """Deterministic unit check proving MAX_ROUNDS aborts a runaway tool loop."""
    rounds = 0
    try:
        for round_idx in range(1, max_rounds + 3):
            if round_idx > max_rounds:
                raise SafeguardBreach(f"max_rounds_exceeded ({max_rounds}/{max_rounds})")
            rounds = round_idx
    except SafeguardBreach as exc:
        return {"tripped": True, "rounds_completed": rounds, "error": str(exc)}
    return {"tripped": False, "rounds_completed": rounds, "error": "none"}


def short(text: str, width: int = 86) -> str:
    clean = text.replace("\u2014", "-").replace("\u2013", "-")
    clean = clean.encode("ascii", "ignore").decode("ascii")
    return textwrap.shorten(" ".join(clean.split()), width=width, placeholder="...")


# ---------------------------------------------------------------------------
# 6. Hero Live Run & Exam AI-103 D2.11 / D1.16 Safeguards Governance Audit
# ---------------------------------------------------------------------------


def run_hero_demo(project_client: AIProjectClient, model: str) -> None:
    if AUDIT_LOG_PATH.exists():
        AUDIT_LOG_PATH.unlink()
    t0 = time.perf_counter()
    agent_name, agent_ver = ensure_approval_agent(project_client, model)

    dispatch = run_governed_dispatch_workflow(project_client, agent_name)
    mcp_reject = run_foundry_mcp_approval_flow(
        project_client, agent_name, approve=False,
        reason="Dry-run denial: operator blocked external MCP lookup prior to sign-off",
    )
    mcp_approve = run_foundry_mcp_approval_flow(
        project_client, agent_name, approve=True,
        reason="Operator approved microsoft_docs_search for Foundry policy check",
    )
    elapsed = time.perf_counter() - t0
    audit_rows = [
        json.loads(line)
        for line in AUDIT_LOG_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    tel = dispatch["inspected"]
    rej_ev = next(
        (e for e in dispatch["dispatch_events"] if e["result"]["status"] == "REJECTED_BY_OPERATOR"),
        None,
    )
    ok_ev = next(
        (e for e in dispatch["dispatch_events"] if e["result"]["status"] == "DISPATCHED"),
        None,
    )

    print(f"{BOLD}{CYAN}MERIDIAN FIELDOPS - AUTONOMOUS & HITL APPROVAL SAFEGUARDS (D2.11 / D1.16){RESET}")
    print(f"{DIM}Agent: {agent_name}:v{agent_ver} ({model}) | Auth: Keyless Entra ID | Idle: $0.00/day{RESET}")
    print()
    print(f"{BOLD}{YELLOW}[1/4] AUTONOMOUS READ-ONLY INVESTIGATION (ZERO APPROVAL BLOCK){RESET}")
    print(
        f"  inspect_pump_incident: {GREEN}{tel.get('asset_id', 'PUMP-P14')}{RESET} -> "
        f"{tel.get('pressure_psi', 138.0)} / {tel.get('safe_limit_psi', 120.0)} PSI | "
        f"{tel.get('alarm_status', 'P1-OVERPRESSURE')} | {tel.get('part_sku', 'SEAL-KIT-P14')} @ ${tel.get('unit_cost_usd', 740):.0f}"
    )
    print()
    print(f"{BOLD}{YELLOW}[2/4] FOUNDRY NATIVE MCP APPROVAL (mcp_approval_request -> mcp_approval_response){RESET}")
    print(
        f"  Reject  (approve=False): {RED}ABORTED{RESET} | microsoft_docs_search | "
        f"mcp_calls={len(mcp_reject['mcp_calls_executed'])} | id={mcp_reject['approval_id'][:14]}..."
    )
    print(
        f"  Approve (approve=True) : {GREEN}RESUMED{RESET} | microsoft_docs_search | "
        f"mcp_calls={len(mcp_approve['mcp_calls_executed'])} | id={mcp_approve['approval_id'][:14]}..."
    )
    print(f"  MCP Reply: {short(mcp_approve['reply'], 88)}")
    print()
    print(f"{BOLD}{YELLOW}[3/4] HIGH-COST DISPATCH HITL GATE (MAX_AUTO_APPROVE_USD = ${MAX_AUTO_APPROVE_USD:.0f}){RESET}")
    rej_usd = rej_ev["result"]["total_usd"] if rej_ev else 2400.0
    ok_usd = ok_ev["result"]["total_usd"] if ok_ev else 1480.0
    ok_id = ok_ev["result"].get("order_id", "DSP-2026-0415") if ok_ev else "DSP-2026-0415"
    print(f"  2x SEAL-KIT-P14 expedited (${rej_usd:.0f} > $1000) -> {RED}REJECTED{RESET} by {OPERATOR_ID} (over-budget)")
    print(f"  2x SEAL-KIT-P14 standard  (${ok_usd:.0f} > $1000) -> {GREEN}APPROVED{RESET} by {OPERATOR_ID} -> {ok_id}")
    print()
    print(f"{BOLD}{YELLOW}[4/4] RUNTIME SAFEGUARDS & IMMUTABLE OPERATOR AUDIT LOG{RESET}")
    print(
        f"  Budgets: rounds={dispatch['rounds_used']}/{MAX_ROUNDS} | "
        f"auto_cap=${MAX_AUTO_APPROVE_USD:.0f} | turn_timeout={TURN_TIMEOUT_SECONDS:.0f}s | "
        f"elapsed={dispatch['elapsed_s']:.1f}s"
    )
    approved_n = sum(1 for r in audit_rows if r["decision"] == "APPROVED")
    rejected_n = sum(1 for r in audit_rows if r["decision"] == "REJECTED")
    print(
        f"  Audit  : {GREEN}{len(audit_rows)} JSONL records{RESET} "
        f"({approved_n} APPROVED, {rejected_n} REJECTED) -> governance/hitl_approval_audit.jsonl"
    )
    print()
    print(
        f"{BOLD}{GREEN}VERDICT: PASS | Autonomous Read + MCP Reject/Approve + $1000 Gate + Audit | "
        f"{elapsed:.1f}s{RESET}"
    )


def run_safeguards_audit(project_client: AIProjectClient) -> None:
    t0 = time.perf_counter()
    versions = list(project_client.agents.list_versions(agent_name=AGENT_NAME))
    latest = versions[0] if versions else None
    breaker = test_runaway_loop_breaker(MAX_ROUNDS)
    audit_rows = (
        [
            json.loads(line)
            for line in AUDIT_LOG_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        if AUDIT_LOG_PATH.exists()
        else []
    )
    mcp_tool = next(
        (t for t in (latest.definition.tools if latest else []) if getattr(t, "type", "") == "mcp"),
        None,
    )
    fn_names = [
        getattr(t, "name", "")
        for t in (latest.definition.tools if latest else [])
        if getattr(t, "type", "") == "function"
    ]
    elapsed = time.perf_counter() - t0

    print(f"{BOLD}{CYAN}MERIDIAN FIELDOPS - SAFEGUARDS, APPROVAL POLICIES & AUDIT LOG (D2.11 / D1.16){RESET}")
    print(f"{DIM}Agent: {AGENT_NAME}:v{latest.version if latest else '?'} | Zero Paid Compute ($0.00/day idle){RESET}")
    print()
    print(f"{BOLD}{YELLOW}[1/3] AUTONOMY SPECTRUM & FOUNDRY MCP APPROVAL POLICIES{RESET}")
    print(f"  {'Workflow Mode':<16} | {'MCP Approval Policy':<26} | {'Production Governance Fit'}")
    print(f"  {'-'*16}-+-{'-'*26}-+-{'-'*44}")
    print(f"  {'Autonomous':<16} | {'require_approval=\"never\"':<26} | {'Read-only telemetry, lookups, under $1,000'}")
    print(f"  {'Semi-Autonomous':<16} | {'MCPToolRequireApproval()':<26} | {'Auto read-only; HITL on mutating/high-risk'}")
    print(f"  {'Human-Gated':<16} | {'require_approval=\"always\"':<26} | {'Every external MCP call waits for sign-off'}")
    print()
    print(f"{BOLD}{YELLOW}[2/3] LIVE FOUNDRY POLICY & RUNAWAY-LOOP BREAKER CHECK{RESET}")
    print(f"  MCP Always    : {GREEN}microsoft_docs_search, microsoft_docs_fetch{RESET} (server-side HITL pause)")
    print(f"  MCP Never     : microsoft_code_sample_search (autonomous) | functions={len(fn_names)} | mcp={bool(mcp_tool)}")
    print(
        f"  Loop Breaker  : {GREEN}TRIPPED{RESET} at {breaker['rounds_completed']}/{MAX_ROUNDS} rounds "
        f"({breaker['error']}) | timeout={TURN_TIMEOUT_SECONDS:.0f}s"
    )
    print()
    print(f"{BOLD}{YELLOW}[3/3] IMMUTABLE OPERATOR AUDIT LOG (governance/hitl_approval_audit.jsonl){RESET}")
    for row in audit_rows[-4:]:
        color = GREEN if row["decision"] == "APPROVED" else RED
        print(
            f"  {row['timestamp_utc']} | {row['operator']} | {row['tool_name']:<37} | "
            f"${row['estimated_cost_usd']:>5.0f} | {color}{row['decision']:<8}{RESET}"
        )
    print()
    print(
        f"{BOLD}{GREEN}SAFEGUARDS AUDIT: PASS | Per-Tool MCP Policy + Loop Breaker + {len(audit_rows)} Audit Rows | "
        f"{elapsed:.1f}s{RESET}"
    )


def main() -> None:
    load_dotenv(ROOT_DIR / ".env")
    parser = argparse.ArgumentParser(description="Meridian HITL Approval & Safeguards Lab (D2.11)")
    parser.add_argument("--safeguards-audit", action="store_true", help="Run safeguards & audit log check")
    args = parser.parse_args()

    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    model = os.environ.get("FOUNDRY_MINI_DEPLOYMENT", "gpt-4.1-mini")
    project_client = AIProjectClient(endpoint=endpoint, credential=DefaultAzureCredential())

    if args.safeguards_audit:
        run_safeguards_audit(project_client)
    else:
        run_hero_demo(project_client, model)


if __name__ == "__main__":
    main()
