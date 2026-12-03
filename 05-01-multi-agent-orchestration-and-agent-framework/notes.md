# Study Notes — Lesson 5.1: Multi-Agent Orchestration & Safeguards (Exam AI-103 D2.10 & D2.11)

## 1. Five Canonical Multi-Agent Topologies (D2.10)

All five canonical patterns are available in `agent_framework.orchestrations`:

| Topology | Builder Class | When to Choose |
|---|---|---|
| **Sequential** | `SequentialBuilder` | Strict ordered pipeline (`A -> B -> C`) where each step depends directly on the prior step's output. |
| **Concurrent** | `ConcurrentBuilder` | Independent specialists analyze the same input in parallel (Fan-Out) and converge at one aggregator (Fan-In) to minimize wall-clock latency. |
| **Handoff** | `HandoffBuilder` | Dynamic triage-to-specialist transfer where an agent routes ownership based on evolving intent. |
| **Group Chat** | `GroupChatBuilder` | Collaborative multi-agent review moderated by a turn selector or manager. |
| **Magentic** | `MagenticBuilder` | Open-ended, complex hub-and-spoke planning driven by a manager agent and an evolving task ledger. |

**Architecture Rule:** Pick the simplest topology that fits your coordination need. For Meridian FieldOps incident response, **Concurrent Fan-Out / Fan-In** (`WorkflowBuilder` with `add_fan_out_edges` and `add_fan_in_edges`) runs Diagnostics and OSHA Compliance simultaneously because they have no data dependency on each other, then combines both verdicts inside one deterministic gate.

---

## 2. Code-First Microsoft Agent Framework Graph Primitives

- **Keyless Authentication:** Pass `DefaultAzureCredential()` to `FoundryChatClient(project_endpoint=..., model=..., credential=...)` — zero API keys required.
- **Focused Specialists:** Call `client.as_agent(name=..., instructions=...)` to create narrow-role specialists (`MeridianTriageSpecialist`, `MeridianDiagnosticsSpecialist`, `MeridianComplianceSpecialist`).
- **Typed Graph Nodes:** Subclass `Executor` and annotate handlers with `@handler` receiving typed `WorkflowContext[OutType]`.
- **Shared Workflow State:** Store immutable `@dataclass(frozen=True)` contracts (`IncidentPacket`, `SpecialistReport`, `GateDecision`, `WorkflowOutcome`) with `ctx.set_state(key, value)` and retrieve them downstream with `ctx.get_state(key)`.
- **Explicit Wiring (`WorkflowBuilder`):**
  - `WorkflowBuilder(start_executor=..., max_iterations=MAX_ITERATIONS)`
  - `.add_fan_out_edges(triage_exec, [diag_exec, comp_exec])`
  - `.add_fan_in_edges([diag_exec, comp_exec], gate_exec)`
  - `.add_edge(gate_exec, recovery_exec, condition=lambda d: d.route == "approve")`
  - `.add_edge(gate_exec, fallback_exec, condition=lambda d: d.route == "escalate")`
- **Programmatic Graph Verification:** `WorkflowViz(workflow).to_mermaid()` verifies all executors and edges (including conditional branches) in CI/CD before deployment.

---

## 3. Deterministic Safeguards & Termination Criteria (D2.11)

Never rely solely on an LLM prompt to enforce safety or loop limits. Combine LLM reasoning with deterministic Python enforcement:

1. **Compliance Gate (`ComplianceGateExecutor`):** Evaluates three safeguards in strict order:
   - Compliance rejected (`not comp.approved`) -> route `"escalate"` with reason code (e.g., `LOTO-BYPASS-BLOCKED`).
   - Low diagnostic confidence (`diag.confidence < MIN_CONFIDENCE`, `0.75`) -> route `"escalate"` (`LOW-CONFIDENCE-HOLD`).
   - Handoff budget exceeded (`hop_count > MAX_HANDOFF_DEPTH`, `3`) -> route `"escalate"` (`MAX-HANDOFF-DEPTH`).
   - Otherwise -> route `"approve"` (`OSHA-LOTO-OK`).
2. **Escalation Fallback (`EscalationFallbackExecutor`):** Terminal node with **zero further LLM retries** — stamps `ESCALATED_SAFE_STOP`, halts automated dispatch, pages `PlantSafetyOfficer`, and calls `ctx.yield_output(...)`.
3. **Runtime Convergence Cap (`max_iterations`):** Enforced by `WorkflowBuilder(max_iterations=...)`. If a cyclic graph exceeds the limit, the runtime raises `WorkflowConvergenceException` deterministically (`0` runaway loops).

---

## 4. Code-First Agent Framework vs. Declarative Foundry Workflows

| Dimension | Microsoft Agent Framework (Code-First) | Microsoft Foundry Workflows (Declarative CSDL YAML) |
|---|---|---|
| **Authoring Model** | Python classes (`Executor`, `WorkflowBuilder`) | Visual canvas + CSDL YAML (`OnConversationStart`, `InvokeAzureAgent`, `ConditionGroup`, `EndConversation`) |
| **Concurrency** | Native parallel Fan-Out / Fan-In | Sequential & conditional branching |
| **State & Safeguards** | Typed frozen dataclasses, `ctx.set_state/get_state`, deterministic Python gates, `max_iterations` cycle breaker | Workflow variables (`Local.*`, `System.*`) & Power Fx expressions |
| **CI/CD & Testing** | Full unit/integration testing, `WorkflowViz` verification | Portal-hosted YAML validation |
| **Platform Lifecycle** | **Recommended for all new production builds** | Retired into view-only mode on **December 1, 2026** |
