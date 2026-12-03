# Lesson 3.1: Connecting Apps to Microsoft Foundry with `azure-ai-projects` v2 & Responses API

**Course:** Microsoft Exam AI-103 — Azure AI Apps & Agents Developer  
**Exam Objectives Covered:** D2.1 (LLMs, small models, code/reasoning models, multimodal models), D2.5 (Foundry SDKs & connectors), D2.6 (Configure an application to connect to a Microsoft Foundry project)

## Included Files

- [`foundry_responses_client.py`](./foundry_responses_client.py) — Unified keyless Python client using `AIProjectClient` (`azure-ai-projects` v2) and `DefaultAzureCredential` to discover project connections and deployments, run 4 Responses API workloads (`gpt-4.1`, `gpt-4.1-mini`, `gpt-5.4-mini` with `reasoning={"effort": "low"}`, and multimodal `gpt-4.1` vision), chain turns via `previous_response_id`, and stream live deltas with TTFT measurement.
- [`generate_gauge_image.py`](./generate_gauge_image.py) — Generates the synthetic industrial pressure gauge PNG (`apps/assets/pump_p14_gauge.png`, 138 PSI vs. 120 PSI max safe limit) used for multimodal vision inspection.
- [`.env.example`](./.env.example) — Zero-secret environment configuration template (`FOUNDRY_PROJECT_ENDPOINT` and deployment names, zero API keys).
- [`notes.md`](./notes.md) — Concise Exam AI-103 study notes covering D2.1, D2.5, and D2.6.

## Quick Start

1. Authenticate to Azure CLI with Microsoft Entra ID (required when `disableLocalAuth` is enforced on your Foundry resource):
   ```bash
   az login
   ```
2. Install dependencies with `uv` (or `pip`):
   ```bash
   uv add azure-ai-projects azure-identity openai python-dotenv pillow
   ```
3. Copy `.env.example` to `.env` and fill in your Foundry Project endpoint (`https://<your-foundry-resource>.services.ai.azure.com/api/projects/<your-project>`) and deployment names.
4. Generate the synthetic Pump P-14 pressure gauge PNG:
   ```bash
   uv run python generate_gauge_image.py
   ```
5. Run the unified 6-call dashboard:
   ```bash
   uv run python foundry_responses_client.py
   ```
6. Run the focused live stateful chaining (`previous_response_id`) and real-time streaming (`stream=True`) mode:
   ```bash
   uv run python foundry_responses_client.py --live
   ```

## Security Reminder

Never commit real `.env` files, tenant IDs, subscription IDs, or API keys to source control. Use keyless `DefaultAzureCredential` with Microsoft Entra ID RBAC (`Azure AI User` / `Cognitive Services OpenAI User`) whenever local authentication is disabled.
