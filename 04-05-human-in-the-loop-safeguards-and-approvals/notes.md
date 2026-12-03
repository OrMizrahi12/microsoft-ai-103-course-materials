# Lesson 4.5 Study Notes — Safeguards & Human-in-the-Loop Approvals (Exam AI-103 D2.11, D1.16)

## 1. Three Workflow Autonomy Modes (Exam AI-103 Decision Matrix)

| Mode | Policy Configuration | Best Fit on Exam AI-103 | Trade-Off |
|---|---|---|---|
| **Autonomous** | `require_approval="never"` | Read-only lookups, telemetry reads, low-cost actions `<= $1,000` | Fastest UX, zero friction; unsafe for destructive or high-cost mutations |
| **Semi-Autonomous** | `MCPToolRequireApproval(always=..., never=...)` + spend gate | Production workflows pairing fast autonomous diagnostics with human sign-off on high-risk actions | Balanced speed and control; prevents operator alert fatigue |
| **Human-Gated** | `require_approval="always"` | High-regulation environments where every external call needs explicit sign-off | Maximum control; slower turnaround and higher operator review load |

**Design Rule:** Keep read-only investigation tools in the autonomous (`never`) path so operators stay sharp for genuine financial, safety, or mutating risk.

## 2. Native Microsoft Foundry MCP Approval Policies (`azure-ai-projects` v2)

- Configure per-tool governance server-side on `MCPTool`:
  ```python
  MCP_APPROVAL_POLICY = MCPToolRequireApproval(
      always=MCPToolFilter(tool_names=["microsoft_docs_search", "microsoft_docs_fetch"]),
      never=MCPToolFilter(tool_names=["microsoft_code_sample_search"]),
  )
  ```
- When the agent invokes a tool in `always`, Microsoft Foundry halts server-side before remote execution and returns an `mcp_approval_request` item with a unique `id`.
- Resume cleanly by sending an `mcp_approval_response` payload referencing `approval_request_id` and `approve: bool`:
  - `approve=False` -> safe server-side abort (`mcp_calls=0`, zero side effects).
  - `approve=True` -> executes the paused remote tool (`mcp_calls=1`) and returns grounded output.
- **Live Responses API Wire Nuance:** Send the `reason` field on the wire payload only when `approve=False`; omit `reason` when `approve=True` while persisting the operator's full justification locally to your immutable audit log in both cases.

## 3. Runtime Safeguard Breakers (Objective D1.16)

- **`MAX_ROUNDS = 5` (Step / Loop Breaker):** Raises `SafeguardBreach` if tool-call recursion exceeds the configured ceiling, preventing infinite model loops and runaway token spend.
- **`MAX_AUTO_APPROVE_USD = 1000.0` (Spend Cap):** Auto-approves low-cost routine actions inside delegated authority while pausing high-cost mutations (`> $1,000`) for named operator sign-off (`REJECTED_BY_OPERATOR` vs `APPROVED`).
- **`TURN_TIMEOUT_SECONDS = 45.0` (Wall-Clock Guard):** Prevents stalled downstream dependencies from hanging an incident workflow indefinitely.
- **Explicit Fallback Instructions:** Tell the model inside `AGENT_INSTRUCTIONS` how to adapt after a rejection (for example, switching from `$2,400` expedited charter to `$1,480` standard shipping) so denial triggers safe recovery instead of stalling.

## 4. Immutable Operator Audit Trail (`governance/hitl_approval_audit.jsonl`)

Append one JSONL record per decision capturing:
- `approval_id`, `conversation_id`, `operator` (e.g., `ops-lead-chen`)
- `tool_name`, `estimated_cost_usd`
- `decision` (`AUTO_APPROVED`, `APPROVED`, `REJECTED`), `reason`, `timestamp_utc`

## 5. Microsoft Foundry Portal Playground Approval Scopes

When a governed Prompt Agent pauses inside Foundry Playground:
- The approval card displays the exact tool name and arguments alongside **`Approve`** and **`Deny`** controls and trace pills (`mcp_list_tools`, `mcp_approval_request`).
- Clicking **`Approve`** exposes three built-in scopes:
  - **`Approve once`** — Single-call least-privilege permission (recommended default).
  - **`Always approve this tool`** — Session-level trust for that specific MCP tool.
  - **`Always approve all tools`** — Broad session-level trust across all MCP tools.
