# Exam AI-103 Study Notes — Objectives D1.15 & D1.16

## Core Principle
Content filters govern **what a model says**; agent governance controls **what an agent executes**, **who authorized it**, and **how every tool call is proven afterward**. Always enforce governance **outside the prompt** in declarative policy + middleware + Azure RBAC.

---

## Objective D1.16: Governing Agent Behavior (Oversight, Constraints & Tool-Access Controls)

### 1. Agent Identity Separation & Control-Plane RBAC
- Never run an agent under a human developer's login or with `Owner`/`Contributor` roles.
- Assign a dedicated Entra ID **User-Assigned Managed Identity (UAMI)** (e.g., `id-meridian-agent-worker`) with least-privilege data-plane roles only:
  - `Cognitive Services OpenAI User` (Foundry OpenAI resource)
  - `Foundry User` (Foundry project)
  - `Key Vault Secrets User` (Key Vault)
  - `Search Index Data Reader` (Azure AI Search)
- Keep `disableLocalAuth: true` (zero API keys) and propagate `meridian.caller_id` separately from `meridian.agent_identity` in every span and audit entry.

### 2. Four Oversight Modes & Least-Privilege Tool Matrix
| Oversight Mode | Tool Scope | When to Choose on Exam AI-103 | Control Mechanism |
|---|---|---|---|
| **Autonomous** | `read_only` | Non-mutating fact gathering (SOP search, telemetry reads) | Auto-executed, full trace + provenance |
| **Human-on-the-Loop (HOTL)** | `write_bounded` | Low-impact, **reversible** mutations under a spend cap (e.g., `<= $500`) | Immediate execution + operator alert + `RBK-*` rollback token |
| **Human-in-the-Loop (HITL)** | `write_privileged` | High-cost (`> $1,000`) or **irreversible** actions | **Pause** before handler runs (`PAUSED_AWAITING_APPROVAL`), require role-matched cryptographic signature to resume |
| **Hard Denied** | `denied` | Safety-critical or forbidden actuators (e.g., `disable_safety_interlock`) | Always rejected with `ToolPolicyViolation` |

### 3. Operational Constraints & Evaluation Order
- Externalize `max_tool_calls_per_run`, spend caps (`max_autonomous_spend_usd`, `max_hotl_spend_usd`, `hitl_approval_threshold_usd`), and `allowed_domains` in `policy_manifest.json`.
- **Critical Ordering Rule:** Evaluate **hard policy denials and domain checks BEFORE step budgets**. A forbidden safety-interlock call must always log as `DENIED_TOOL_POLICY` (`ToolPolicyViolation`) in security telemetry—even if the agent has already hit its step budget—so a policy breach is never disguised as a routine quota error.

---

## Objective D1.15: Auditing, Provenance Metadata & Approval Workflows

### 1. Cryptographically Bound HITL Approvals
- Mint an `ApprovalTicket` containing `ticket_id`, `tool_name`, `args_sha256`, `estimated_cost_usd`, `required_role`, and `caller_id`.
- Compute `approval_sig_sha256` over the canonical JSON of `ticket_id + tool_name + args_sha256 + approver_id + approver_role + approved_at_utc + reason`.
- **Why hash `args_sha256`?** Prevents an agent from obtaining approval for a cheap/benign payload and swapping arguments before execution resumes.

### 2. Tamper-Evident Hash-Chained Audit Ledger
- Append canonical JSON records (`audit_ledger.jsonl`) with `seq`, `timestamp_utc`, `trace_id`, `span_id`, `caller_id`, `agent_identity`, `args_sha256`, `provenance` (`model_deployment`, `prompt_template_version`, `source_doc_ids`), `prev_hash` (starting at `GENESIS`), and `entry_hash = SHA-256(canonical_entry)`.
- `verify_audit_chain()` walks from `GENESIS` and recomputes every digest; altering even a single byte anywhere in history immediately breaks verification.

### 3. End-to-End Azure Observability & KQL Schema Gotcha
- Emit OpenTelemetry spans using **GenAI semantic conventions** (`gen_ai.system`, `gen_ai.operation.name`, `gen_ai.agent.name`, `gen_ai.tool.name`, `gen_ai.request.model`) alongside custom governance attributes (`meridian.caller_id`, `meridian.agent_identity`, `meridian.oversight_mode`, `meridian.policy.decision`, `meridian.approval_id`, `meridian.approver_id`, `meridian.provenance.source_ids`).
- Export via `AzureMonitorTraceExporter` into Application Insights (`appi-*`) backed by Log Analytics (`log-*`) and surfaced in **Microsoft Foundry -> Observe -> Monitor**.
- **Exam KQL Schema Tip:**
  - **Application Insights Logs** queries table `dependencies` with column `customDimensions["..."]`.
  - **Log Analytics Workspace** queries table `AppDependencies` with column `Properties["..."]`.
