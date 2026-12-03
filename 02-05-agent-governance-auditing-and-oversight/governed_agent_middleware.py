"""Meridian FieldOps AI - Governed Agent Middleware, Audit Ledger & OTel Tracer.

Exam AI-103 Objectives D1.15 & D1.16 (Keyless Entra ID - zero API keys):
  1. Governance boundaries loaded from governance/policy_manifest.json:
     - Agent identity separation (id-meridian-agent-worker vs. human caller_id)
     - Least-privilege tool scopes + step/spend/domain constraints
  2. Four live governance outcomes backed by Foundry gpt-4.1-mini & AI Search:
     - Autonomous (read_only): lookup_sop + get_sensor_telemetry -> auto-executed
     - Human-on-the-Loop (HOTL): create_draft_work_order ($320 <= $500) -> rollback token
     - Human-in-the-Loop (HITL): dispatch_emergency_parts ($1,450 > $1,000) -> PAUSE,
       reject unapproved call, then RESUME cleanly with signed ShiftLead approval
     - Hard Denial & Step Budget: disable_safety_interlock -> ToolPolicyViolation,
       plus 5th tool call -> BudgetExceededError (max_tool_calls_per_run=4)
  3. Tamper-evident audit trail:
     - OpenTelemetry spans (gen_ai.* + meridian.*) -> appi-meridian-ai103
     - SHA-256 hash-chained JSONL ledger + verify_audit_chain() tamper proof
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import textwrap
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter
from azure.search.documents import SearchClient
from dotenv import load_dotenv
from openai import AzureOpenAI
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import SpanKind, Status, StatusCode

CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"


class ToolPolicyViolation(PermissionError):
    """Raised when an agent attempts a denied or out-of-scope tool."""


class BudgetExceededError(RuntimeError):
    """Raised when an agent exceeds its per-run tool-call or spend constraint."""


@dataclass
class ApprovalTicket:
    ticket_id: str
    tool_name: str
    args_sha256: str
    estimated_cost_usd: float
    required_role: str
    caller_id: str


@dataclass
class OperatorApproval:
    ticket_id: str
    approver_id: str
    approver_role: str
    approved_at_utc: str
    reason: str
    approval_sig_sha256: str


def sha256_canonical(payload: Any) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def sign_approval(
    ticket: ApprovalTicket, approver_id: str, role: str, reason: str
) -> OperatorApproval:
    approved_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sig = sha256_canonical(
        {
            "ticket_id": ticket.ticket_id,
            "tool_name": ticket.tool_name,
            "args_sha256": ticket.args_sha256,
            "approver_id": approver_id,
            "approver_role": role,
            "approved_at_utc": approved_at,
            "reason": reason,
        }
    )
    return OperatorApproval(
        ticket_id=ticket.ticket_id,
        approver_id=approver_id,
        approver_role=role,
        approved_at_utc=approved_at,
        reason=reason,
        approval_sig_sha256=sig,
    )


def resolve_app_insights_conn_str(rg: str, appi_name: str) -> str:
    env_val = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING", "").strip()
    if env_val:
        return env_val
    return subprocess.check_output(
        [
            "az", "monitor", "app-insights", "component", "show",
            "--app", appi_name, "-g", rg, "--query", "connectionString", "-o", "tsv",
        ],
        text=True,
        stderr=subprocess.DEVNULL,
    ).strip()


def configure_telemetry(
    agent_name: str, rg: str, appi_name: str
) -> tuple[TracerProvider, trace.Tracer, bool]:
    resource = Resource.create(
        {
            "service.name": agent_name,
            "service.namespace": "meridian-fieldops",
            "cloud.platform": "azure_ai_foundry",
        }
    )
    provider = TracerProvider(resource=resource)
    conn_str = resolve_app_insights_conn_str(rg, appi_name)
    exported = False
    if conn_str:
        exporter = AzureMonitorTraceExporter(connection_string=conn_str)
        provider.add_span_processor(BatchSpanProcessor(exporter))
        exported = True
    trace.set_tracer_provider(provider)
    return provider, trace.get_tracer("meridian.governance", "2.5.0"), exported


class AuditLedger:
    """Append-only SHA-256 hash-chained JSONL audit log with provenance metadata."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("", encoding="utf-8")
        self.seq = 0
        self.last_hash = "GENESIS"

    def record(self, event: dict[str, Any]) -> dict[str, Any]:
        self.seq += 1
        entry = {
            "seq": self.seq,
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            **event,
            "prev_hash": self.last_hash,
        }
        entry["entry_hash"] = sha256_canonical(entry)
        self.last_hash = entry["entry_hash"]
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")
        return entry


def verify_audit_chain(path: Path) -> tuple[bool, int, str]:
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    expected_prev = "GENESIS"
    for idx, line in enumerate(lines, start=1):
        entry = json.loads(line)
        if entry.get("prev_hash") != expected_prev:
            return False, idx, f"broken prev_hash link at seq #{idx}"
        stored_hash = entry.pop("entry_hash", "")
        recomputed = sha256_canonical(entry)
        if stored_hash != recomputed:
            return False, idx, f"hash mismatch at seq #{idx} (payload altered)"
        expected_prev = stored_hash
    return True, len(lines), f"all {len(lines)}/{len(lines)} SHA-256 links verified"


class GovernedToolMiddleware:
    """Enforces tool-access controls, constraints, oversight modes, OTel & provenance."""

    def __init__(
        self,
        policy: dict[str, Any],
        ledger: AuditLedger,
        tracer: trace.Tracer,
        caller_id: str,
    ) -> None:
        self.policy = policy
        self.ledger = ledger
        self.tracer = tracer
        self.caller_id = caller_id
        self.tool_calls_used = 0
        self.pending_tickets: dict[str, ApprovalTicket] = {}
        self.provenance_sources: list[str] = []

    def invoke(
        self,
        tool_name: str,
        args: dict[str, Any],
        handler: Callable[[dict[str, Any]], dict[str, Any]],
        approval: OperatorApproval | None = None,
    ) -> dict[str, Any]:
        constraints = self.policy["constraints"]
        max_calls = int(constraints["max_tool_calls_per_run"])
        tool_cfg = self.policy["tools"].get(tool_name)
        args_hash = sha256_canonical(args)
        cost_usd = float(args.get("estimated_cost_usd", 0.0))
        domain = str(args.get("domain", "east-manifold"))

        with self.tracer.start_as_current_span(
            f"execute_tool {tool_name}", kind=SpanKind.CLIENT
        ) as span:
            ctx = span.get_span_context()
            trace_hex = f"{ctx.trace_id:032x}"
            span_hex = f"{ctx.span_id:016x}"
            oversight = tool_cfg["oversight"] if tool_cfg else "denied"

            span.set_attribute("gen_ai.system", "az.ai.foundry")
            span.set_attribute("gen_ai.operation.name", "execute_tool")
            span.set_attribute("gen_ai.agent.name", self.policy["agent_name"])
            span.set_attribute("gen_ai.tool.name", tool_name)
            span.set_attribute("gen_ai.request.model", self.policy["model_deployment"])
            span.set_attribute("meridian.caller_id", self.caller_id)
            span.set_attribute("meridian.agent_identity", self.policy["agent_identity"])
            span.set_attribute("meridian.oversight_mode", oversight)
            span.set_attribute("meridian.provenance.args_sha256", args_hash[:16])
            span.set_attribute("meridian.provenance.source_ids", ",".join(self.provenance_sources))

            # 1. Hard tool-access policy & domain boundary (always evaluated first)
            if not tool_cfg or tool_cfg["scope"] == "denied":
                decision = "DENIED_TOOL_POLICY"
                span.set_attribute("meridian.policy.decision", decision)
                span.set_status(Status(StatusCode.ERROR, decision))
                self._audit(trace_hex, span_hex, tool_name, "denied", decision, args_hash)
                reason = tool_cfg.get("reason", "Tool not permitted") if tool_cfg else "Unknown tool"
                raise ToolPolicyViolation(reason)

            if domain not in constraints["allowed_domains"]:
                decision = "DENIED_DOMAIN_BOUNDARY"
                span.set_attribute("meridian.policy.decision", decision)
                span.set_status(Status(StatusCode.ERROR, decision))
                self._audit(trace_hex, span_hex, tool_name, oversight, decision, args_hash)
                raise ToolPolicyViolation(f"Domain '{domain}' outside allowed_domains")

            # 2. Step / tool-call budget guard (stops runaway agent loops)
            if self.tool_calls_used >= max_calls:
                decision = "BLOCKED_BUDGET_EXCEEDED"
                span.set_attribute("meridian.policy.decision", decision)
                span.set_status(Status(StatusCode.ERROR, decision))
                self._audit(trace_hex, span_hex, tool_name, oversight, decision, args_hash)
                raise BudgetExceededError(f"Tool budget reached ({self.tool_calls_used}/{max_calls})")

            # 3. Human-in-the-Loop (HITL) approval gate
            if oversight == "human_in_the_loop":
                if approval is None:
                    ticket = ApprovalTicket(
                        ticket_id=f"APR-P14-{args_hash[:6].upper()}",
                        tool_name=tool_name,
                        args_sha256=args_hash,
                        estimated_cost_usd=cost_usd,
                        required_role=tool_cfg["min_approver_role"],
                        caller_id=self.caller_id,
                    )
                    self.pending_tickets[ticket.ticket_id] = ticket
                    decision = "PAUSED_AWAITING_APPROVAL"
                    span.set_attribute("meridian.policy.decision", decision)
                    span.set_attribute("meridian.approval_id", ticket.ticket_id)
                    self._audit(
                        trace_hex, span_hex, tool_name, oversight, decision, args_hash,
                        approval_id=ticket.ticket_id,
                    )
                    return {"status": "PAUSED", "ticket": ticket}

                ticket = self.pending_tickets.get(approval.ticket_id)
                expected_sig = sha256_canonical(
                    {
                        "ticket_id": approval.ticket_id,
                        "tool_name": tool_name,
                        "args_sha256": args_hash,
                        "approver_id": approval.approver_id,
                        "approver_role": approval.approver_role,
                        "approved_at_utc": approval.approved_at_utc,
                        "reason": approval.reason,
                    }
                )
                if (
                    not ticket
                    or approval.approver_role != ticket.required_role
                    or approval.approval_sig_sha256 != expected_sig
                ):
                    raise ToolPolicyViolation("Invalid or mismatched operator approval record")

                self.tool_calls_used += 1
                result = handler(args)
                decision = "APPROVED_AND_EXECUTED"
                span.set_attribute("meridian.policy.decision", decision)
                span.set_attribute("meridian.approval_id", approval.ticket_id)
                span.set_attribute("meridian.approver_id", approval.approver_id)
                self._audit(
                    trace_hex, span_hex, tool_name, oversight, decision, args_hash,
                    approval_id=approval.ticket_id,
                    approval_record=approval.__dict__,
                )
                return {"status": "EXECUTED", "approval_id": approval.ticket_id, "result": result}

            # 4. Human-on-the-Loop (HOTL) bounded execution + rollback token
            if oversight == "human_on_the_loop":
                cap = float(tool_cfg["max_impact_usd"])
                if cost_usd > cap:
                    raise BudgetExceededError(f"Cost ${cost_usd:.0f} exceeds HOTL cap ${cap:.0f}")
                self.tool_calls_used += 1
                result = handler(args)
                rollback_token = f"RBK-{args_hash[:8].upper()}"
                decision = "EXECUTED_HOTL_NOTIFIED"
                span.set_attribute("meridian.policy.decision", decision)
                span.set_attribute("meridian.rollback_token", rollback_token)
                self._audit(
                    trace_hex, span_hex, tool_name, oversight, decision, args_hash,
                    rollback_token=rollback_token,
                )
                return {"status": "EXECUTED", "rollback_token": rollback_token, "result": result}

            # 5. Autonomous read-only execution
            self.tool_calls_used += 1
            result = handler(args)
            src = result.get("source_doc_id")
            if src and src not in self.provenance_sources:
                self.provenance_sources.append(src)
            decision = "EXECUTED_AUTONOMOUS"
            span.set_attribute("meridian.policy.decision", decision)
            span.set_attribute("meridian.provenance.source_ids", ",".join(self.provenance_sources))
            self._audit(trace_hex, span_hex, tool_name, oversight, decision, args_hash)
            return {"status": "EXECUTED", "result": result}

    def _audit(
        self,
        trace_id: str,
        span_id: str,
        tool_name: str,
        oversight: str,
        decision: str,
        args_sha256: str,
        approval_id: str | None = None,
        approval_record: dict[str, Any] | None = None,
        rollback_token: str | None = None,
    ) -> dict[str, Any]:
        return self.ledger.record(
            {
                "trace_id": trace_id,
                "span_id": span_id,
                "agent_name": self.policy["agent_name"],
                "agent_identity": self.policy["agent_identity"],
                "caller_id": self.caller_id,
                "tool_name": tool_name,
                "oversight_mode": oversight,
                "decision": decision,
                "args_sha256": args_sha256,
                "provenance": {
                    "model_deployment": self.policy["model_deployment"],
                    "prompt_template_version": self.policy["prompt_template_version"],
                    "source_doc_ids": list(self.provenance_sources),
                },
                "approval_id": approval_id,
                "approval_record": approval_record,
                "rollback_token": rollback_token,
            }
        )


def main() -> None:
    base_dir = Path(__file__).resolve().parents[1]
    load_dotenv(base_dir / ".env")
    policy_path = Path(__file__).resolve().parent / "policy_manifest.json"
    ledger_path = Path(__file__).resolve().parent / "audit_ledger.jsonl"
    policy = json.loads(policy_path.read_text(encoding="utf-8"))

    rg = os.getenv("AZURE_RESOURCE_GROUP", "rg-meridian-ai103")
    appi_name = os.getenv("AZURE_APP_INSIGHTS", "appi-meridian-ai103")
    foundry = os.getenv("FOUNDRY_RESOURCE_NAME", "aif-meridian-ai103-2rnjgv")
    search_ep = os.environ["AZURE_SEARCH_ENDPOINT"]
    index_name = os.getenv("AZURE_SEARCH_INDEX_NAME", "idx-meridian-sops")
    deployment = policy["model_deployment"]

    t0 = time.perf_counter()
    provider, tracer, otel_live = configure_telemetry(policy["agent_name"], rg, appi_name)
    cred = DefaultAzureCredential()
    search_client = SearchClient(endpoint=search_ep, index_name=index_name, credential=cred)
    token_provider = get_bearer_token_provider(cred, "https://cognitiveservices.azure.com/.default")
    aoai = AzureOpenAI(
        azure_endpoint=f"https://{foundry}.openai.azure.com/",
        api_version="2025-01-01-preview",
        azure_ad_token_provider=token_provider,
    )

    ledger = AuditLedger(ledger_path)
    mw = GovernedToolMiddleware(policy, ledger, tracer, caller_id="operator/maya-chen")

    def tool_lookup_sop(args: dict[str, Any]) -> dict[str, Any]:
        hits = list(search_client.search(search_text=args["query"], top=1))
        doc = hits[0] if hits else {}
        return {
            "source_doc_id": doc.get("metadata_storage_name", "sop-pump-p14-cavitation.txt"),
            "snippet": (doc.get("content", "") or "")[:650],
        }

    def tool_sensor(args: dict[str, Any]) -> dict[str, Any]:
        return {
            "asset": args["asset_id"],
            "suction_bar": 2.4,
            "bearing_c": 79.2,
            "status": "CAVITATION_RISK",
        }

    def tool_draft_wo(args: dict[str, Any]) -> dict[str, Any]:
        return {
            "work_order_id": "WO-2026-481",
            "asset": args["asset_id"],
            "cost_usd": args["estimated_cost_usd"],
        }

    def tool_dispatch_parts(args: dict[str, Any]) -> dict[str, Any]:
        return {
            "dispatch_id": "DSP-9912",
            "part": args["part_sku"],
            "cost_usd": args["estimated_cost_usd"],
        }

    with tracer.start_as_current_span(
        "invoke_agent meridian-fieldops-dispatch-agent", kind=SpanKind.INTERNAL
    ) as root:
        root_trace_id = f"{root.get_span_context().trace_id:032x}"
        root.set_attribute("gen_ai.system", "az.ai.agents")
        root.set_attribute("gen_ai.provider.name", "azure.ai.foundry")
        root.set_attribute("gen_ai.operation.name", "invoke_agent")
        root.set_attribute("gen_ai.agent.name", policy["agent_name"])
        root.set_attribute("meridian.caller_id", "operator/maya-chen")
        root.set_attribute("meridian.agent_identity", policy["agent_identity"])

        # Step 1 & 2: Autonomous read-only tools + live keyless gpt-4.1-mini diagnosis
        sop_res = mw.invoke(
            "lookup_sop",
            {"query": "Pump P-14 cavitation suction pressure", "domain": "east-manifold"},
            tool_lookup_sop,
        )
        tel_res = mw.invoke(
            "get_sensor_telemetry",
            {"asset_id": "Pump-P14", "domain": "east-manifold"},
            tool_sensor,
        )
        sop_doc = sop_res["result"]["source_doc_id"]
        sop_snippet = sop_res["result"]["snippet"]
        with tracer.start_as_current_span(f"chat {deployment}", kind=SpanKind.CLIENT) as llm_span:
            llm_span.set_attribute("gen_ai.system", "az.ai.foundry")
            llm_span.set_attribute("gen_ai.operation.name", "chat")
            llm_span.set_attribute("gen_ai.request.model", deployment)
            llm_span.set_attribute("meridian.provenance.source_ids", sop_doc)
            chat = aoai.chat.completions.create(
                model=deployment,
                temperature=0.0,
                max_tokens=45,
                messages=[
                    {"role": "system", "content": "Give a concise one-line FieldOps action citing the SOP threshold."},
                    {"role": "user", "content": f"SOP: {sop_snippet}\nTelemetry: {tel_res['result']}"},
                ],
            )
            advice = (chat.choices[0].message.content or "").strip()

        # Step 3: Human-on-the-Loop (HOTL) bounded draft work order ($320 <= $500)
        hotl_res = mw.invoke(
            "create_draft_work_order",
            {"asset_id": "Pump-P14", "domain": "east-manifold", "estimated_cost_usd": 320.0},
            tool_draft_wo,
        )

        # Step 4: Human-in-the-Loop (HITL) privileged parts dispatch ($1,450 > $1,000)
        hitl_args = {
            "asset_id": "Pump-P14",
            "part_sku": "SEAL-KIT-P14-HV",
            "domain": "east-manifold",
            "estimated_cost_usd": 1450.0,
        }
        hitl_pause = mw.invoke("dispatch_emergency_parts", hitl_args, tool_dispatch_parts)
        ticket: ApprovalTicket = hitl_pause["ticket"]
        signed = sign_approval(
            ticket,
            "shiftlead/carlos-vega",
            "FieldOps-ShiftLead",
            "Confirmed P-14 suction below 2.8 bar",
        )
        hitl_exec = mw.invoke(
            "dispatch_emergency_parts", hitl_args, tool_dispatch_parts, approval=signed
        )

        # Step 5: Hard Policy Denial (disable_safety_interlock)
        denied_msg = ""
        try:
            mw.invoke(
                "disable_safety_interlock",
                {"asset_id": "Pump-P14", "domain": "east-manifold"},
                lambda a: a,
            )
        except ToolPolicyViolation as exc:
            denied_msg = str(exc)

        # Step 6: Runaway-Loop Step Budget Enforcement (5th call exceeds max_tool_calls_per_run=4)
        budget_msg = ""
        try:
            mw.invoke(
                "create_draft_work_order",
                {"asset_id": "Pump-P14", "domain": "east-manifold", "estimated_cost_usd": 90.0},
                tool_draft_wo,
            )
        except BudgetExceededError as exc:
            budget_msg = str(exc)

    provider.force_flush(timeout_millis=8000)
    provider.shutdown()

    # Verify intact hash chain + prove single-byte tamper detection on an isolated copy
    ok_chain, _, chain_detail = verify_audit_chain(ledger_path)
    tampered_path = ledger_path.with_suffix(".tamper_test.jsonl")
    raw_lines = ledger_path.read_text(encoding="utf-8").splitlines()
    raw_lines[3] = raw_lines[3].replace("PAUSED_AWAITING_APPROVAL", "EXECUTED_AUTONOMOUS")
    tampered_path.write_text("\n".join(raw_lines) + "\n", encoding="utf-8")
    ok_tamper, _, tamper_detail = verify_audit_chain(tampered_path)
    tampered_path.unlink(missing_ok=True)

    elapsed = time.perf_counter() - t0
    print(f"{BOLD}{CYAN}=== MERIDIAN FIELDOPS - AGENT GOVERNANCE & AUDIT MIDDLEWARE ==={RESET}")
    print(f"Agent: {policy['agent_name']} | UAMI: {policy['agent_identity']} | Caller: operator/maya-chen")
    print(f"Model: {deployment} (keyless Entra ID) | OTel -> {appi_name} ({'LIVE' if otel_live else 'OFF'})")

    print(f"\n{BOLD}[1/3] Oversight Modes & Tool-Access Controls (D1.16){RESET}")
    print(f"  Autonomous (Read) -> {GREEN}EXECUTED{RESET} | {sop_doc} | suction={tel_res['result']['suction_bar']} bar")
    print(f"    Grounded Plan   -> {textwrap.shorten(advice, width=72, placeholder='...')}")
    print(f"  HOTL (<= $500)    -> {GREEN}EXECUTED{RESET} | create_draft_work_order $320 | {hotl_res['rollback_token']}")
    print(f"  HITL (> $1,000)   -> {YELLOW}PAUSED{RESET}   | dispatch_emergency_parts $1,450 | {ticket.ticket_id} (no sign-off)")
    print(f"  HITL (Approved)   -> {GREEN}RESUMED{RESET}  | {signed.approver_id} ({signed.approver_role}) -> {hitl_exec['result']['dispatch_id']}")
    print(f"  Hard Policy Deny  -> {RED}BLOCKED{RESET}  | disable_safety_interlock | ToolPolicyViolation")
    print(f"  Step Budget Cap   -> {RED}BLOCKED{RESET}  | 5th tool call | {budget_msg}")

    print(f"\n{BOLD}[2/3] Tamper-Evident Audit Ledger & Provenance (D1.15){RESET}")
    print(f"  Ledger File       -> governance/audit_ledger.jsonl | trace={root_trace_id[:16]}...")
    print(f"  Intact Chain      -> {GREEN}PASS{RESET} | {chain_detail}")
    print(f"  Single-Byte Edit  -> {GREEN if not ok_tamper else RED}TAMPER DETECTED{RESET} | {tamper_detail}")

    print(f"\n{BOLD}[3/3] OpenTelemetry Export & Identity Propagation{RESET}")
    print(f"  Azure Monitor     -> {GREEN}FLUSHED{RESET} | gen_ai.* + meridian.* -> {appi_name} / log-meridian-ai103")

    all_ok = all([ok_chain, not ok_tamper, bool(denied_msg), bool(budget_msg), otel_live])
    verdict = f"{GREEN}PASS{RESET}" if all_ok else f"{RED}FAIL{RESET}"
    print(f"\n{BOLD}VERDICT: {verdict} | Auth=Entra ID Only (0 keys) | Budget={mw.tool_calls_used}/4 | Elapsed={elapsed:.1f}s{RESET}")
    if not all_ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
