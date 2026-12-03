# Lesson 2.5 — Governing Agent Behavior: Auditing, Provenance, Oversight & Tool-Access Controls

Complete learner materials for **Microsoft Exam AI-103** (Section 2 Finale), covering **Objectives D1.15 & D1.16**.

## Files Included

- `policy_manifest.json` — Declarative external governance manifest defining agent identity, model/prompt versions, step/spend/domain operational constraints, and the 4-tier least-privilege tool matrix (`read_only` Autonomous, `write_bounded` HOTL, `write_privileged` HITL, and `denied`).
- `governed_agent_middleware.py` — Keyless Python middleware implementing `AuditLedger` (SHA-256 hash-chained JSONL), `verify_audit_chain()`, OpenTelemetry `gen_ai.*` + `meridian.*` span export to Application Insights, hard-denial-first ordering, step-budget enforcement, signed HITL approvals, and HOTL rollback tokens.
- `check_agent_identity.sh` — Azure CLI verification script inspecting dedicated Entra ID User-Assigned Managed Identity separation and least-privilege RBAC assignments.
- `audit_trace_query.kql` — KQL audit query for Application Insights Logs (`dependencies` / `customDimensions`), with notes for Log Analytics (`AppDependencies` / `Properties`).
- `.env.example` — Template environment variables (zero API keys; uses keyless `DefaultAzureCredential`).
- `notes.md` — Concise Exam AI-103 quick-reference notes for Objectives D1.15 and D1.16.

## Quick Start

1. Authenticate to Azure via Entra ID (`az login`) with your least-privilege account or managed identity.
2. Copy `.env.example` to `.env` and fill in your Azure resource names and Search endpoint.
3. Install dependencies:
   ```bash
   uv add azure-identity azure-search-documents openai python-dotenv opentelemetry-sdk azure-monitor-opentelemetry
   ```
4. Verify your agent's Entra ID identity separation and RBAC posture:
   ```bash
   bash check_agent_identity.sh
   ```
5. Run the governed agent middleware end to end (places `policy_manifest.json` alongside `governed_agent_middleware.py`):
   ```bash
   uv run python governed_agent_middleware.py
   ```
6. Open **Microsoft Foundry -> Observe -> Monitor** and **Application Insights -> Transaction search / Logs** to inspect live spans and run `audit_trace_query.kql`.
