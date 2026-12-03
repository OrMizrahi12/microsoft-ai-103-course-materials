# Lesson 4.5: Autonomous & Semi-Autonomous Agents with Safeguards and Human-in-the-Loop Approvals

**Course:** Microsoft Exam AI-103 — Azure AI Apps & Agents Developer  
**Exam Objectives Covered:** **D2.11** (Build autonomous or semiautonomous workflows with safeguards and approval flow controls), **D1.16** (Govern agent behavior)

## Included Files

- [`hitl_approval_agent.py`](./hitl_approval_agent.py) — Keyless Python HITL approval and governance workflow using `AIProjectClient` (`azure-ai-projects` v2), `openai` (Responses API & Conversations), and `DefaultAzureCredential` (zero API keys) to:
  - Register `MeridianApprovalAgent` (`PromptAgentDefinition`, `$0.00/day` idle) attaching Microsoft Learn `MCPTool` with per-tool `MCPToolRequireApproval` (`always=["microsoft_docs_search", "microsoft_docs_fetch"]`, `never=["microsoft_code_sample_search"]`), autonomous read-only `FunctionTool` `inspect_pump_incident`, and `$1,000` cost-gated `FunctionTool` `execute_emergency_dispatch`.
  - Prove live server-side `mcp_approval_request` pause -> `mcp_approval_response` resume for both `approve=False` (`ABORTED`, `mcp_calls=0`) and `approve=True` (`RESUMED`, `mcp_calls=1`, honoring the Responses API wire rule that `reason` is sent only when `approve=False` while logging the full operator justification locally in both cases).
  - Run an autonomous read-only pump inspection (`PUMP-P14`, `138.0 / 120.0 PSI`, `P1-OVERPRESSURE`) followed by a `$1,000` dispatch HITL gate where `ops-lead-chen` rejects a `$2,400` expedited charter and the agent automatically adapts to an approved `$1,480` standard shipment (`DSP-2026-0415`).
  - Enforce `MAX_ROUNDS = 5`, `MAX_AUTO_APPROVE_USD = 1000.0`, `TURN_TIMEOUT_SECONDS = 45.0` (`SafeguardBreach`), and append-only JSONL operator logging (`governance/hitl_approval_audit.jsonl`).
  - Run `--safeguards-audit` to compare the three Exam AI-103 autonomy modes (`Autonomous`, `Semi-Autonomous`, `Human-Gated`), verify live Foundry per-tool MCP policies, trip the deterministic `Loop Breaker` at `5/5` rounds (`max_rounds_exceeded`), and inspect all persisted JSONL audit rows.
- [`.env.example`](./.env.example) — Zero-secret environment configuration template (`FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_MINI_DEPLOYMENT`, `AZURE_REGION`; zero API keys).
- [`notes.md`](./notes.md) — Concise Exam AI-103 Objectives D2.11 & D1.16 safeguards, MCP approval policy, and HITL governance study sheet.

## Quick Start

1. Sign in to Azure CLI with Microsoft Entra ID (required when `disableLocalAuth` is enforced):
   ```bash
   az login
   ```
2. Install Python dependencies with `uv` (or `pip`):
   ```bash
   uv add azure-ai-projects azure-identity openai python-dotenv
   ```
3. Copy `.env.example` to `.env` and populate your Microsoft Foundry project endpoint and model deployment name (`gpt-4.1-mini`).
4. Run the live end-to-end HITL approval workflow (autonomous read, MCP reject/approve, `$1,000` dispatch gate, and JSONL audit log):
   ```bash
   uv run python hitl_approval_agent.py
   ```
5. Run the Exam AI-103 Safeguards & Governance Audit (autonomy modes, live Foundry policy inspection, deterministic loop breaker test, and JSONL audit log viewer):
   ```bash
   uv run python hitl_approval_agent.py --safeguards-audit
   ```

## Security Reminder

Never commit real `.env` files, tenant IDs, subscription IDs, or API keys to source control. Use keyless `DefaultAzureCredential` with Microsoft Entra ID RBAC (`Azure AI User`) whenever local key authentication is disabled.
