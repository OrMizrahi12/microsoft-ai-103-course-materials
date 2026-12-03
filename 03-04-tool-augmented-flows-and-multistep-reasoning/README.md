# Lesson 3.4: Tool-Augmented Flows, Function Calling & Multi-Step Reasoning Pipelines

**Course:** Microsoft Exam AI-103 — Azure AI Apps & Agents Developer  
**Exam Objective Covered:** **D2.3** (Design workflows, tool-augmented flows, and multistep reasoning pipelines)

## Included Files

- [`tool_augmented_diagnostics.py`](./tool_augmented_diagnostics.py) — Keyless Python multi-step diagnostic workflow using `AIProjectClient` (`azure-ai-projects` v2), `openai` (Responses API + OpenAI v1 embeddings), `azure-search-documents`, `pydantic`, and `DefaultAzureCredential` (zero API keys) to:
  - Enforce closed strict JSON tool schemas (`strict: True`, `additionalProperties: False`, explicit `enum` and `required` lists) across custom telemetry, inventory, fallback manifold, and live SOP search tools.
  - Execute Stage 1 (**Plan**) with `gpt-4.1-mini` via `responses.parse(text_format=DiagnosticPlan)` at `temperature=0.0`.
  - Execute Stage 2 (**Retrieve**) with `parallel_tool_calls=True` inside a bounded `MAX_TOOL_ROUNDS = 4` loop using `ThreadPoolExecutor(max_workers=4)` and `previous_response_id=resp.id` server-side state chaining.
  - Demonstrate deterministic tool error recovery: `get_asset_telemetry("P-14", "primary")` returns structured JSON (`status: "ERROR"`, `code: "SENSOR_TIMEOUT"`, `retryable: false`, `fallback_tool: "get_backup_manifold_reading"`) instead of raising an unhandled exception, routing Turn 2 cleanly to `backup_manifold:B-NORTH`.
  - Execute Stage 3 (**Compute**) using Microsoft Foundry's built-in Responses API Code Interpreter (`{"type": "code_interpreter", "container": {"type": "auto"}}`, `tool_choice="required"`, `include=["code_interpreter_call.outputs"]`) for auditable Python math (`npsh_margin_ft=4.3`, `vib_rms_mms=6.12`, `kit_total_usd=750.0`).
  - Execute Stage 4 (**Synthesize**) with `gpt-5.4-mini` (`reasoning={"effort": "low"}`, `responses.parse(text_format=DiagnosticWorkOrder)`) to produce a verified, citation-checked maintenance work order (`WO-P14-0414`, `Priority=P2-High`).
- [`.env.example`](./.env.example) — Zero-secret environment configuration template (`FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_RESOURCE_NAME`, `AZURE_SEARCH_ENDPOINT`, deployment names; zero API keys).
- [`notes.md`](./notes.md) — Concise Exam AI-103 Objective D2.3 study sheet covering strict schemas, parallel calling, deterministic recovery, built-in vs. custom tools, and Workflow Pipeline vs. Autonomous Agent trade-offs.

## Quick Start

1. Sign in to Azure CLI with Microsoft Entra ID (required when `disableLocalAuth` is enforced):
   ```bash
   az login
   ```
2. Install Python dependencies with `uv` (or `pip`):
   ```bash
   uv add azure-ai-projects azure-identity openai azure-search-documents pydantic python-dotenv
   ```
3. Copy `.env.example` to `.env` and populate your Microsoft Foundry project endpoint, Foundry resource name, Azure AI Search endpoint, and model deployment names (`gpt-4.1-mini`, `gpt-5.4-mini`, and `text-embedding-3-large`).
4. Ensure your Azure AI Search Hybrid RRF index (`idx-meridian-sops-rag` from Lesson 3.3) is populated, then run the full 4-stage Hero pipeline:
   ```bash
   uv run python tool_augmented_diagnostics.py
   ```
5. Inspect Turn 1 parallel fan-out, structured `SENSOR_TIMEOUT` error JSON, and Turn 2 `previous_response_id` recovery live:
   ```bash
   uv run python tool_augmented_diagnostics.py --inspect-recovery
   ```
6. Audit the real Python code executed inside Foundry's Code Interpreter sandbox, the verified `DiagnosticWorkOrder`, and the Exam D2.3 Workflow-vs-Agent decision matrix:
   ```bash
   uv run python tool_augmented_diagnostics.py --inspect-compute
   ```

## Security Reminder

Never commit real `.env` files, tenant IDs, subscription IDs, or API keys to source control. Use keyless `DefaultAzureCredential` with Microsoft Entra ID RBAC (`Azure AI User` and `Search Index Data Reader`) whenever local key authentication is disabled.
