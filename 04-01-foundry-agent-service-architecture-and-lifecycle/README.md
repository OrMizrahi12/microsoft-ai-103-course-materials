# Lesson 4.1: Foundry Agent Service — Prompt Agents, Hosted Agents, Roles & Conversations

**Course:** Microsoft Exam AI-103 — Azure AI Apps & Agents Developer  
**Exam Objectives Covered:** **D2.7** (Define agent roles, goals, conversation-tracking approach, and tool schemas), **D1.7** (Configure model and agent deployments), **D1.4** (Choose memory and tool services)

## Included Files

- [`meridian_triage_agent.py`](./meridian_triage_agent.py) — Keyless Python agent lifecycle script using `AIProjectClient` (`azure-ai-projects` v2), `openai` (Responses API & Conversations), and `DefaultAzureCredential` (zero API keys) to:
  - Register immutable declarative Prompt Agent versions (`MeridianTriageAgent:1` intake baseline with 0 tools and `MeridianTriageAgent:2` with strict `FunctionTool` `get_asset_dispatch_profile`, `strict=True`, `additionalProperties: False`) via `project_client.agents.create_version`.
  - Create a durable server-side `Conversation` (`openai_client.conversations.create`) and route Turn 1 (`v1`) and Turn 2 (`v2`) on the same `conv.id` via `extra_body={"agent_reference": ...}` without repeating `"Pump P-14"`.
  - Execute the deterministic `function_call` -> `function_call_output` round-trip and verify all 6 persisted server-side items via `openai_client.conversations.items.list()`.
  - Run `--compare-architectures` to inspect the SDK `AgentKind` enum, compare Prompt Agents vs Hosted Agents vs App-Managed loops, serialize a dry-run `HostedAgentDefinition.as_dict()` contract (`$0.00` compute provisioned), diff live `v1` vs `v2` versions, and print the Exam AI-103 Conversation-Tracking Decision Guide.
- [`.env.example`](./.env.example) — Zero-secret environment configuration template (`FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_MINI_DEPLOYMENT`, `AZURE_REGION`; zero API keys).
- [`notes.md`](./notes.md) — Concise Exam AI-103 Objectives D2.7, D1.7 & D1.4 architecture, versioning, and state-tracking cheat sheet.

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
4. Run the live `v1 -> v2` Prompt Agent creation and server-side Conversation demo:
   ```bash
   uv run python meridian_triage_agent.py
   ```
5. Run the Exam AI-103 Architecture Audit (Prompt vs Hosted vs App-Managed, dry-run `HostedAgentDefinition`, live `v1` vs `v2` diff):
   ```bash
   uv run python meridian_triage_agent.py --compare-architectures
   ```

## Security Reminder

Never commit real `.env` files, tenant IDs, subscription IDs, or API keys to source control. Use keyless `DefaultAzureCredential` with Microsoft Entra ID RBAC (`Azure AI User`) whenever local key authentication is disabled.
