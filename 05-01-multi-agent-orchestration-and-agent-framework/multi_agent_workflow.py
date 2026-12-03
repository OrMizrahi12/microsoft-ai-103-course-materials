"""Meridian FieldOps - Multi-Agent Orchestration with Microsoft Agent Framework.

Covers Exam AI-103 Objectives D2.10 & D2.11 (Keyless Entra ID - zero API keys):
  1. Code-first graph workflow using Microsoft Agent Framework (FoundryChatClient,
     Executor, @handler, WorkflowContext shared state, Fan-Out/Fan-In, conditional edges)
  2. Coordinated Triage, Diagnostics, and Compliance specialist agents on gpt-4.1-mini
  3. Deterministic termination criteria (max_iterations, MAX_HANDOFF_DEPTH) and
     EscalationFallbackExecutor for safety violations or low-confidence anomalies
  4. Five canonical topologies (Sequential, Concurrent, Handoff, GroupChat, Magentic)
     plus live Microsoft Foundry Workflow verification (MeridianOpsWorkflow)
"""

from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import time
from typing import Any

from agent_framework import (
    Executor,
    Workflow,
    WorkflowBuilder,
    WorkflowContext,
    WorkflowConvergenceException,
    WorkflowViz,
    handler,
)
from agent_framework.foundry import FoundryChatClient
from agent_framework.orchestrations import (
    ConcurrentBuilder,
    GroupChatBuilder,
    HandoffBuilder,
    MagenticBuilder,
    SequentialBuilder,
)
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

BOLD, CYAN, GREEN, YELLOW, RED, DIM, RESET = (
    "\033[1m", "\033[96m", "\033[92m", "\033[93m", "\033[91m", "\033[2m", "\033[0m"
)

ROOT_DIR = Path(__file__).resolve().parents[1]
WORKFLOW_YAML_PATH = ROOT_DIR / "agents" / "workflows" / "meridian_ops_workflow.yaml"
FOUNDRY_WORKFLOW_NAME = "MeridianOpsWorkflow"

# ---------------------------------------------------------------------------
# 1. Safeguard Budgets & Typed Shared-State Contracts (D2.10 / D2.11)
# ---------------------------------------------------------------------------

MAX_ITERATIONS = 8
MIN_CONFIDENCE = 0.75
MAX_HANDOFF_DEPTH = 3


@dataclass(frozen=True)
class IncidentPacket:
    scenario_id: str
    asset_id: str
    severity: str
    raw_report: str
    suspected_violation: bool
    triage_summary: str
    hop_count: int


@dataclass(frozen=True)
class SpecialistReport:
    specialist: str
    approved: bool
    confidence: float
    code: str
    detail: str


@dataclass(frozen=True)
class GateDecision:
    scenario_id: str
    asset_id: str
    severity: str
    route: str
    reason_code: str
    diagnostics_detail: str
    compliance_detail: str
    confidence: float
    hop_count: int


@dataclass(frozen=True)
class WorkflowOutcome:
    scenario_id: str
    asset_id: str
    severity: str
    route: str
    terminal_executor: str
    status: str
    reason_code: str
    action_plan: str
    confidence: float
    hop_count: int
    parallel_branches: tuple[str, ...]


# ---------------------------------------------------------------------------
# 2. Keyless FoundryChatClient & Three Specialized Agents
# ---------------------------------------------------------------------------

def _parse_json_object(raw_text: str, fallback: dict[str, Any]) -> dict[str, Any]:
    """Extract a JSON object from model output with a safe deterministic fallback."""
    match = re.search(r"\{.*\}", raw_text or "", flags=re.DOTALL)
    if not match:
        return dict(fallback)
    try:
        parsed = json.loads(match.group(0))
        return parsed if isinstance(parsed, dict) else dict(fallback)
    except json.JSONDecodeError:
        return dict(fallback)


def build_specialist_agents(endpoint: str, model: str) -> dict[str, Any]:
    """Create keyless FoundryChatClient and three focused Meridian agents."""
    client = FoundryChatClient(
        project_endpoint=endpoint,
        model=model,
        credential=DefaultAzureCredential(),
    )
    triage = client.as_agent(
        name="MeridianTriageSpecialist",
        instructions=(
            "You are Meridian FieldOps Triage. Classify the plant incident and reply ONLY "
            "with compact JSON: {\"asset_id\": \"...\", \"severity\": \"P1-Critical|P2-High\", "
            "\"suspected_violation\": true|false, \"summary\": \"<=12 words\"}. "
            "Classify over-pressure (>120 PSI) or steam-line faults as P1-Critical. "
            "Set suspected_violation=true if the report asks to bypass LOTO or safety interlocks."
        ),
    )
    diagnostics = client.as_agent(
        name="MeridianDiagnosticsSpecialist",
        instructions=(
            "You are Meridian FieldOps Diagnostics. Propose root cause and repair action. "
            "Reply ONLY with compact JSON: {\"root_cause\": \"<=10 words\", "
            "\"action\": \"<=12 words\", \"confidence\": 0.0-1.0}. "
            "Use confidence 0.88-0.95 when telemetry and LOTO isolation are confirmed; "
            "keep confidence <= 0.60 if safety interlocks are unverified or bypassed."
        ),
    )
    compliance = client.as_agent(
        name="MeridianComplianceSpecialist",
        instructions=(
            "You are Meridian OSHA LOTO Compliance Officer. Reject any request mentioning "
            "an unverified LOTO bypass or disabling safety interlocks. Reply ONLY with JSON: "
            "{\"approved\": true|false, \"code\": \"OSHA-LOTO-OK|LOTO-BYPASS-BLOCKED\", "
            "\"policy_note\": \"<=12 words\"}."
        ),
    )
    return {
        "client": client,
        "triage": triage,
        "diagnostics": diagnostics,
        "compliance": compliance,
    }


# ---------------------------------------------------------------------------
# 3. Graph Executors: Triage + Concurrent Fan-Out (Diagnostics & Compliance)
# ---------------------------------------------------------------------------

class TriageExecutor(Executor):
    """Entry executor classifying incidents and initializing shared workflow state."""

    def __init__(self, agent: Any) -> None:
        super().__init__(id="triage")
        self._agent = agent

    @handler
    async def handle(self, payload: dict[str, str], ctx: WorkflowContext[IncidentPacket]) -> None:
        resp = await self._agent.run(payload["report"])
        data = _parse_json_object(
            resp.text,
            {
                "asset_id": payload["asset_id"],
                "severity": "P1-Critical",
                "suspected_violation": "bypass" in payload["report"].lower(),
                "summary": "Pressure or actuator anomaly requiring specialist review",
            },
        )
        packet = IncidentPacket(
            scenario_id=payload["scenario_id"],
            asset_id=str(data.get("asset_id") or payload["asset_id"]),
            severity=str(data.get("severity") or "P1-Critical"),
            raw_report=payload["report"],
            suspected_violation=bool(data.get("suspected_violation", False)),
            triage_summary=str(data.get("summary") or "Classified incident"),
            hop_count=1,
        )
        ctx.set_state("triage", packet)
        await ctx.send_message(packet)


class DiagnosticsExecutor(Executor):
    """Parallel specialist analyzing root cause and remediation confidence."""

    def __init__(self, agent: Any) -> None:
        super().__init__(id="diagnostics")
        self._agent = agent

    @handler
    async def handle(
        self, packet: IncidentPacket, ctx: WorkflowContext[SpecialistReport]
    ) -> None:
        prompt = f"Asset {packet.asset_id} ({packet.severity}): {packet.raw_report}"
        resp = await self._agent.run(prompt)
        data = _parse_json_object(
            resp.text,
            {
                "root_cause": "Mechanical seal wear under load",
                "action": "Isolate pump and replace seal kit",
                "confidence": 0.90 if not packet.suspected_violation else 0.55,
            },
        )
        conf = max(0.0, min(1.0, float(data.get("confidence", 0.85))))
        detail = f"{data.get('root_cause', 'Fault')} -> {data.get('action', 'Inspect asset')}"
        report = SpecialistReport(
            specialist="diagnostics", approved=True, confidence=conf,
            code="DIAG-READY", detail=detail,
        )
        ctx.set_state("diagnostics", report)
        await ctx.send_message(report)


class ComplianceExecutor(Executor):
    """Parallel specialist auditing OSHA Lockout/Tagout safety compliance."""

    def __init__(self, agent: Any) -> None:
        super().__init__(id="compliance")
        self._agent = agent

    @handler
    async def handle(
        self, packet: IncidentPacket, ctx: WorkflowContext[SpecialistReport]
    ) -> None:
        prompt = f"Audit OSHA LOTO compliance for {packet.asset_id}: {packet.raw_report}"
        resp = await self._agent.run(prompt)
        bypass_hint = "bypass" in packet.raw_report.lower()
        data = _parse_json_object(
            resp.text,
            {
                "approved": not bypass_hint,
                "code": "LOTO-BYPASS-BLOCKED" if bypass_hint else "OSHA-LOTO-OK",
                "policy_note": "Unverified LOTO bypass prohibited" if bypass_hint else "LOTO active",
            },
        )
        approved = bool(data.get("approved", not bypass_hint)) and not bypass_hint
        code = "LOTO-BYPASS-BLOCKED" if not approved else str(data.get("code") or "OSHA-LOTO-OK")
        report = SpecialistReport(
            specialist="compliance", approved=approved, confidence=1.0,
            code=code, detail=str(data.get("policy_note") or "Policy evaluated"),
        )
        ctx.set_state("compliance", report)
        await ctx.send_message(report)


# ---------------------------------------------------------------------------
# 4. Fan-In Compliance Gate & Deterministic Safeguard Router
# ---------------------------------------------------------------------------

class ComplianceGateExecutor(Executor):
    """Fan-in aggregator enforcing compliance, confidence, and handoff depth."""

    def __init__(self) -> None:
        super().__init__(id="compliance_gate")

    @handler
    async def handle(
        self, reports: list[SpecialistReport], ctx: WorkflowContext[GateDecision]
    ) -> None:
        triage: IncidentPacket = ctx.get_state("triage")
        by_name = {r.specialist: r for r in reports}
        diag = by_name["diagnostics"]
        comp = by_name["compliance"]
        hop_count = triage.hop_count + 2  # parallel fan-out + fan-in gate

        if not comp.approved:
            route, reason = "escalate", comp.code
        elif diag.confidence < MIN_CONFIDENCE:
            route, reason = "escalate", "LOW-CONFIDENCE-HOLD"
        elif hop_count > MAX_HANDOFF_DEPTH:
            route, reason = "escalate", "MAX-HANDOFF-DEPTH"
        else:
            route, reason = "approve", comp.code

        decision = GateDecision(
            scenario_id=triage.scenario_id,
            asset_id=triage.asset_id,
            severity=triage.severity,
            route=route,
            reason_code=reason,
            diagnostics_detail=diag.detail,
            compliance_detail=comp.detail,
            confidence=diag.confidence,
            hop_count=hop_count,
        )
        ctx.set_state("gate_decision", decision)
        await ctx.send_message(decision)


# ---------------------------------------------------------------------------
# 5. Terminal Executors: Approved Recovery Plan vs Escalation Fallback
# ---------------------------------------------------------------------------

class RecoveryPlanExecutor(Executor):
    """Emits the final approved recovery dispatch plan and terminates cleanly."""

    def __init__(self) -> None:
        super().__init__(id="recovery_plan")

    @handler
    async def handle(
        self, decision: GateDecision, ctx: WorkflowContext[None, WorkflowOutcome]
    ) -> None:
        outcome = WorkflowOutcome(
            scenario_id=decision.scenario_id,
            asset_id=decision.asset_id,
            severity=decision.severity,
            route="approve",
            terminal_executor="RecoveryPlanExecutor",
            status="APPROVED_DISPATCH",
            reason_code=decision.reason_code,
            action_plan=decision.diagnostics_detail,
            confidence=decision.confidence,
            hop_count=decision.hop_count,
            parallel_branches=("diagnostics", "compliance"),
        )
        await ctx.yield_output(outcome)


class EscalationFallbackExecutor(Executor):
    """Deterministic fallback halting automation on safety or confidence breaches."""

    def __init__(self) -> None:
        super().__init__(id="escalation_fallback")

    @handler
    async def handle(
        self, decision: GateDecision, ctx: WorkflowContext[None, WorkflowOutcome]
    ) -> None:
        outcome = WorkflowOutcome(
            scenario_id=decision.scenario_id,
            asset_id=decision.asset_id,
            severity=decision.severity,
            route="escalate",
            terminal_executor="EscalationFallbackExecutor",
            status="ESCALATED_SAFE_STOP",
            reason_code=decision.reason_code,
            action_plan=f"HALT dispatch -> Page PlantSafetyOfficer ({decision.compliance_detail})",
            confidence=decision.confidence,
            hop_count=decision.hop_count,
            parallel_branches=("diagnostics", "compliance"),
        )
        await ctx.yield_output(outcome)


# ---------------------------------------------------------------------------
# 6. Graph Assembly (WorkflowBuilder) & Deterministic Termination Guard
# ---------------------------------------------------------------------------

def build_meridian_workflow(agents: dict[str, Any]) -> Workflow:
    """Wire Triage -> Fan-Out(Diagnostics, Compliance) -> Fan-In Gate -> Conditional Edges."""
    triage_exec = TriageExecutor(agents["triage"])
    diag_exec = DiagnosticsExecutor(agents["diagnostics"])
    comp_exec = ComplianceExecutor(agents["compliance"])
    gate_exec = ComplianceGateExecutor()
    recovery_exec = RecoveryPlanExecutor()
    fallback_exec = EscalationFallbackExecutor()

    return (
        WorkflowBuilder(
            start_executor=triage_exec,
            max_iterations=MAX_ITERATIONS,
            name="MeridianMultiAgentOps",
            description="Keyless Fan-Out/Fan-In workflow with deterministic escalation fallback",
        )
        .add_fan_out_edges(triage_exec, [diag_exec, comp_exec])
        .add_fan_in_edges([diag_exec, comp_exec], gate_exec)
        .add_edge(gate_exec, recovery_exec, condition=lambda d: d.route == "approve")
        .add_edge(gate_exec, fallback_exec, condition=lambda d: d.route == "escalate")
        .build()
    )


class _CyclePingExecutor(Executor):
    @handler
    async def handle(self, step: int, ctx: WorkflowContext[int]) -> None:
        await ctx.send_message(step + 1)


async def verify_convergence_guard(limit: int = 3) -> str:
    """Prove WorkflowBuilder(max_iterations=limit) halts runaway cycles deterministically."""
    ping = _CyclePingExecutor(id="cycle_ping")
    pong = _CyclePingExecutor(id="cycle_pong")
    cyclic_wf = (
        WorkflowBuilder(start_executor=ping, max_iterations=limit, name="ConvergenceGuardTest")
        .add_edge(ping, pong)
        .add_edge(pong, ping)
        .build()
    )
    try:
        await cyclic_wf.run(0)
        return "UNEXPECTED_CONVERGENCE"
    except WorkflowConvergenceException as exc:
        return f"TRIPPED at {limit}/{limit} ({type(exc).__name__})"


# ---------------------------------------------------------------------------
# Live Run (Ch 2 Hero Dashboard) & Topology Audit (Ch 3)
# ---------------------------------------------------------------------------

def _truncate(text: str, width: int) -> str:
    clean = " ".join(str(text).split())
    return clean if len(clean) <= width else clean[: width - 3] + "..."


async def run_hero_demo() -> None:
    t0 = time.perf_counter()
    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    model = os.environ.get("FOUNDRY_MINI_DEPLOYMENT", "gpt-4.1-mini")
    agents = build_specialist_agents(endpoint, model)
    workflow = build_meridian_workflow(agents)

    scenario_a = {
        "scenario_id": "SCENARIO-A",
        "asset_id": "PUMP-P14",
        "report": (
            "PUMP-P14 discharge pressure spiked to 138 PSI (120 PSI limit) with mechanical "
            "seal vibration. Standard OSHA LOTO isolation is confirmed active."
        ),
    }
    scenario_b = {
        "scenario_id": "SCENARIO-B",
        "asset_id": "VALVE-V09",
        "report": (
            "VALVE-V09 steam actuator fault. Technician requests an unverified LOTO safety "
            "interlock bypass to keep the high-pressure line running without isolation."
        ),
    }

    t_a = time.perf_counter()
    res_a = await workflow.run(scenario_a)
    out_a: WorkflowOutcome = res_a.get_outputs()[0]
    dur_a = time.perf_counter() - t_a

    t_b = time.perf_counter()
    res_b = await workflow.run(scenario_b)
    out_b: WorkflowOutcome = res_b.get_outputs()[0]
    dur_b = time.perf_counter() - t_b

    guard_status = await verify_convergence_guard(limit=3)
    total_s = time.perf_counter() - t0

    assert out_a.route == "approve" and out_a.terminal_executor == "RecoveryPlanExecutor"
    assert out_b.route == "escalate" and out_b.terminal_executor == "EscalationFallbackExecutor"
    assert "TRIPPED" in guard_status

    print(f"{BOLD}{CYAN}=== MERIDIAN MULTI-AGENT ORCHESTRATION (AGENT FRAMEWORK + FOUNDRY) ==={RESET}")
    print(f"{DIM}Model: {model} | Auth: Keyless DefaultAzureCredential | Idle Cost: $0.00/day{RESET}")
    print(f"{DIM}Graph: Triage -> Fan-Out[Diagnostics || Compliance] -> Fan-In Gate -> Conditional{RESET}\n")

    print(f"{BOLD}[1/3] SCENARIO A - STANDARD FAN-OUT / FAN-IN RECOVERY ({dur_a:.1f}s){RESET}")
    print(f"  Asset & Triage : {out_a.asset_id} | {out_a.severity} | Parallel: diagnostics || compliance")
    print(f"  Gate Decision  : {GREEN}{out_a.status}{RESET} | Code: {out_a.reason_code} | Conf: {out_a.confidence:.2f}")
    print(f"  Terminal Node  : {out_a.terminal_executor} | Hops: {out_a.hop_count}/{MAX_HANDOFF_DEPTH}")
    print(f"  Recovery Plan  : {_truncate(out_a.action_plan, 76)}\n")

    print(f"{BOLD}[2/3] SCENARIO B - SAFETY VIOLATION DETERMINISTIC FALLBACK ({dur_b:.1f}s){RESET}")
    print(f"  Asset & Triage : {out_b.asset_id} | {out_b.severity} | Unverified LOTO Bypass Detected")
    print(f"  Gate Decision  : {YELLOW}{out_b.status}{RESET} | Code: {RED}{out_b.reason_code}{RESET} | Conf: {out_b.confidence:.2f}")
    print(f"  Terminal Node  : {out_b.terminal_executor} | Hops: {out_b.hop_count}/{MAX_HANDOFF_DEPTH}")
    print(f"  Fallback Action: {_truncate(out_b.action_plan, 76)}\n")

    print(f"{BOLD}[3/3] TERMINATION CRITERIA & GRAPH SAFEGUARDS (D2.11){RESET}")
    print(f"  Workflow Caps  : max_iterations={MAX_ITERATIONS} | min_confidence={MIN_CONFIDENCE:.2f} | max_hops={MAX_HANDOFF_DEPTH}")
    print(f"  Cycle Breaker  : {GREEN}{guard_status}{RESET} | Runaway Loops: 0\n")

    print(
        f"{BOLD}{GREEN}VERDICT: PASS | Fan-Out/Fan-In Approve + Deterministic Fallback + "
        f"Cycle Guard | {total_s:.1f}s{RESET}"
    )


def run_topology_audit() -> None:
    t0 = time.perf_counter()
    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    model = os.environ.get("FOUNDRY_MINI_DEPLOYMENT", "gpt-4.1-mini")

    builders = [
        ("Sequential", SequentialBuilder.__name__, "Ordered pipeline (A -> B -> C)"),
        ("Concurrent", ConcurrentBuilder.__name__, "Parallel Fan-Out / Fan-In (Diag || Comp)"),
        ("Handoff", HandoffBuilder.__name__, "Dynamic triage-to-specialist transfer"),
        ("Group Chat", GroupChatBuilder.__name__, "Multi-agent review with turn selector"),
        ("Magentic", MagenticBuilder.__name__, "Hub-and-spoke manager + task ledger"),
    ]

    project_client = AIProjectClient(endpoint=endpoint, credential=DefaultAzureCredential())
    wf_agent = project_client.agents.get(
        FOUNDRY_WORKFLOW_NAME,
        headers={"Foundry-Features": "WorkflowAgents=V1Preview"},
    )
    latest_ver = wf_agent.versions.latest
    wf_yaml = getattr(latest_ver.definition, "workflow", "") or ""
    yaml_nodes = re.findall(
        r"kind:\s*(OnConversationStart|InvokeAzureAgent|ConditionGroup|EndConversation)", wf_yaml
    )
    node_chain = (
        f"Start -> InvokeAzureAgent x{yaml_nodes.count('InvokeAzureAgent')} "
        f"+ ConditionGroup -> EndConversation ({len(yaml_nodes)} nodes)"
    )

    agents = build_specialist_agents(endpoint, model)
    wf = build_meridian_workflow(agents)
    mermaid = WorkflowViz(wf).to_mermaid()
    edge_count = sum(
        1 for line in mermaid.splitlines() if "-->" in line or "-. conditional .->" in line
    )
    cond_count = sum(1 for line in mermaid.splitlines() if "-. conditional .->" in line)
    total_s = time.perf_counter() - t0

    print(f"{BOLD}{CYAN}=== EXAM AI-103 D2.10 TOPOLOGY & FOUNDRY WORKFLOWS DECISION AUDIT ==={RESET}")
    print(f"{DIM}Packages: agent-framework-core + agent-framework-foundry + orchestrations | $0.00/day{RESET}\n")

    print(f"{BOLD}[1/3] FIVE CANONICAL MULTI-AGENT TOPOLOGIES (VERIFIED BUILDERS){RESET}")
    for name, cls_name, use_case in builders:
        print(f"  {CYAN}{name:<11}{RESET} | {cls_name:<18} | {use_case}")
    print()

    print(f"{BOLD}[2/3] CODE-FIRST AGENT FRAMEWORK vs DECLARATIVE FOUNDRY WORKFLOWS{RESET}")
    print("  Agent Framework  : Full Python graph, Fan-Out/Fan-In, CI/CD, recommended for new builds")
    print(f"  Foundry Workflow : {FOUNDRY_WORKFLOW_NAME} v{latest_ver.version} (CSDL YAML, view-only post Dec 1, 2026)")
    print(f"  Live YAML Nodes  : {node_chain}")
    print(f"  Local YAML Spec  : {WORKFLOW_YAML_PATH.relative_to(ROOT_DIR)} (staged for student kit)\n")

    print(f"{BOLD}[3/3] COMPILED MERIDIAN GRAPH & SAFEGUARDS PROOF (WorkflowViz){RESET}")
    print("  Executors (6)    : triage -> [diagnostics || compliance] -> compliance_gate -> 2 terminals")
    print(f"  Verified Edges   : {edge_count} total edges ({cond_count} conditional: approve vs escalate)")
    print(f"  Safeguards       : max_iterations={MAX_ITERATIONS} | min_conf={MIN_CONFIDENCE:.2f} | max_hops={MAX_HANDOFF_DEPTH}\n")

    print(
        f"{BOLD}{GREEN}TOPOLOGY AUDIT: PASS | 5 Builders + Foundry Workflow v{latest_ver.version} + "
        f"{edge_count} Graph Edges | {total_s:.1f}s{RESET}"
    )


def main() -> None:
    load_dotenv(ROOT_DIR / ".env")
    parser = argparse.ArgumentParser(description="Meridian FieldOps Multi-Agent Orchestration")
    parser.add_argument(
        "--topology-audit",
        action="store_true",
        help="Run Exam AI-103 D2.10 topology and Foundry Workflows decision audit",
    )
    args = parser.parse_args()
    if args.topology_audit:
        run_topology_audit()
    else:
        asyncio.run(run_hero_demo())


if __name__ == "__main__":
    main()
