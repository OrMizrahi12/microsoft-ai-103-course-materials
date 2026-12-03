# Lesson 3.2: Prompt Engineering, Model Parameters & Guaranteed Structured Outputs

**Course:** Microsoft Exam AI-103 — Azure AI Apps & Agents Developer  
**Exam Objectives Covered:** **D2.13** (Tune generation behavior: prompt engineering and model parameters), **D2.5** (Integrate generative workflows using Microsoft Foundry SDKs)

## Included Files

- [`prompts/incident_classifier.prompty`](./prompts/incident_classifier.prompty) — Git-versioned `.prompty` template with YAML front-matter (`api: responses`, `${env:FOUNDRY_MINI_DEPLOYMENT}`, `temperature: 0.0`, `max_output_tokens: 320`, typed `inputs:`), `system:` triage rules, 2 concrete few-shot examples, and `user:` Jinja2 variables.
- [`incident_classifier.py`](./incident_classifier.py) — Keyless Python application using `AIProjectClient` (`azure-ai-projects` v2), `DefaultAzureCredential`, and the OpenAI Responses API to:
  - Parse and render the `.prompty` template via `yaml.safe_load` + `jinja2.Template`.
  - Contrast deterministic `temperature=0.0` (3/3 identical severity codes) against `temperature=0.9` (3/3 distinct alert headlines).
  - Trigger and detect `max_output_tokens=20` truncation via `status == "incomplete"` and `incomplete_details.reason == "max_output_tokens"`.
  - Prove live that `gpt-5.4-mini` rejects `temperature` with `HTTP 400` (`BadRequestError`) and scales `reasoning_tokens` cleanly across `reasoning={"effort": "low"}` and `reasoning={"effort": "medium"}`.
  - Compare legacy `text={"format": {"type": "json_object"}}` against guaranteed Structured Outputs via `client.responses.parse(text_format=WorkOrderClassification)` (`strict: true` constrained decoding + refusal check).
- [`.env.example`](./.env.example) — Zero-secret environment configuration template (`FOUNDRY_PROJECT_ENDPOINT` and model deployment names; zero API keys).
- [`notes.md`](./notes.md) — Concise Exam AI-103 study reference for Objectives D2.13 and D2.5.

## Quick Start

1. Sign in to Azure CLI with Microsoft Entra ID (required when `disableLocalAuth` is enforced on your Foundry resource):
   ```bash
   az login
   ```
2. Install Python dependencies with `uv` (or `pip`):
   ```bash
   uv add azure-ai-projects azure-identity openai pydantic pyyaml jinja2 python-dotenv
   ```
3. Copy `.env.example` to `.env` and fill in your Microsoft Foundry project endpoint and deployment names (`FOUNDRY_MINI_DEPLOYMENT=gpt-4.1-mini`, `FOUNDRY_REASONING_DEPLOYMENT=gpt-5.4-mini`).
4. Run the complete Meridian Incident Classifier & Parameter Lab dashboard:
   ```bash
   uv run python incident_classifier.py
   ```
5. Run the focused side-by-side comparison of legacy `json_object` versus `responses.parse()` Structured Outputs:
   ```bash
   uv run python incident_classifier.py --compare-json
   ```

## Security Reminder

Never commit real `.env` files, tenant IDs, subscription IDs, or API keys to source control. Use keyless `DefaultAzureCredential` with Microsoft Entra ID RBAC (`Azure AI User` / `Cognitive Services OpenAI User`) whenever local authentication is disabled.
