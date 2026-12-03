# Lesson 5.4 — Production Observability: OpenTelemetry Tracing, Token Analytics & Agent Error Analysis

**Course:** Microsoft Exam AI-103 — Developing AI Apps and Agents on Azure  
**Objectives Covered:**
- **D2.12:** Integrate monitoring into deployed agents, evaluate agent behavior, and perform error analysis
- **D2.15:** Set up observability (tracing, token analytics, safety signals, latency breakdowns)

---

## What Is in This Kit

| File | Purpose |
|---|---|
| `otel_observability_and_evals.py` | Complete keyless Python pipeline wiring `azure-monitor-opentelemetry` to Application Insights (`configure_azure_monitor(..., sampling_ratio=1.0)`), redacting `InstrumentationKey`, enforcing `AZURE_TRACING_GEN_AI_CONTENT_RECORDING_ENABLED=false`, emitting a 5-span nested `gen_ai.*` trace tree (`invoke_agent` -> `retrieval` -> `execute_tool` x2 -> `chat`), running keyless `IntentResolutionEvaluator`, `ToolCallAccuracyEvaluator`, and `TaskAdherenceEvaluator` (`azure-ai-evaluation`) on Healthy vs. Flawed trajectories, classifying root-cause failure modes, and querying live `AppDependencies` telemetry via `--observability-audit`. |
| `.env.example` | Environment variable template (keyless Microsoft Entra ID via `DefaultAzureCredential` — no API keys required). |
| `notes.md` | Exam AI-103 D2.12 & D2.15 study sheet: OpenTelemetry GenAI semantic conventions, content recording privacy switch, KQL telemetry queries, agent behavior evaluation rubric, and root-cause error taxonomy. |

---

## Prerequisites

1. **Python 3.11+** with `uv` (or `pip`)
2. **Azure CLI** signed in (`az login`) with **Azure AI User** / **Cognitive Services OpenAI User** RBAC on your Microsoft Foundry project and **Log Analytics Reader** on your connected Log Analytics workspace
3. A Microsoft Foundry project connected to a workspace-based **Application Insights** + **Log Analytics** resource, with `gpt-4.1-mini` (agent inference) and `gpt-4.1` (evaluation judge) deployed keyless

---

## Quick Start

1. Copy `.env.example` to `.env` and fill in your Microsoft Foundry endpoint, resource names, and Log Analytics workspace GUID:
   ```bash
   cp .env.example .env
   ```
2. Install the required packages:
   ```bash
   uv pip install azure-ai-projects azure-ai-evaluation azure-monitor-opentelemetry azure-monitor-query opentelemetry-sdk azure-identity python-dotenv
   ```
3. Run the live traced agent + keyless agent behavior evaluation & root-cause error analysis demo:
   ```bash
   uv run python otel_observability_and_evals.py
   ```
4. Run the live Log Analytics KQL telemetry & Exam AI-103 observability audit:
   ```bash
   uv run python otel_observability_and_evals.py --observability-audit
   ```

---

## Security & Privacy Notes

- **Keyless Entra ID:** Authentication uses `DefaultAzureCredential` for Microsoft Foundry, OpenAI inference, `azure-ai-evaluation` judges, and Log Analytics KQL queries.
- **Connection String Hygiene:** Always redact `InstrumentationKey` before printing connection strings to logs or terminal output.
- **Metadata-Only Default:** Keep `AZURE_TRACING_GEN_AI_CONTENT_RECORDING_ENABLED=false` in production so token usage, latency, and error rates are captured without storing raw user prompts or completions in shared telemetry tables.
