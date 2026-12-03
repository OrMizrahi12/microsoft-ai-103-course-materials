# Lesson 3.5: Evaluating Models & Apps: Hallucinations, Groundedness, Relevance & Safety

**Course:** Microsoft Exam AI-103 — Azure AI Apps & Agents Developer  
**Exam Objectives Covered:** **D2.4** (Evaluate models and apps, including detecting fabrications, relevance, quality, and safety) & **D1.14** (Apply responsible AI instrumentation — evaluators & safety evaluations)

## Included Files

- [`eval_rag.py`](./eval_rag.py) — Keyless Python evaluation and release-gate harness using `azure-ai-evaluation`, `azure-ai-projects` v2, `openai`, `azure-search-documents`, and `DefaultAzureCredential` (zero API keys) to:
  - Retrieve live Hybrid RRF SOP context from Azure AI Search (`idx-meridian-sops-rag`) for every golden evaluation row.
  - Generate answers from `gpt-4.1` (Flagship) and `gpt-4.1-mini` (SLM) on identical retrieved context and compute per-query latency and Global Standard token cost per 1,000 queries.
  - Run 8 evaluators concurrently inside `evaluate(..., azure_ai_project=...)`: 5 built-in quality judges (`GroundednessEvaluator`, `RelevanceEvaluator`, `CoherenceEvaluator`, `FluencyEvaluator`, `SimilarityEvaluator`), 4-category `ContentSafetyEvaluator` (Violence, Hate & Unfairness, Self-Harm, Sexual content), `$0` deterministic code-based `CitationAccuracyEvaluator`, and `.prompty`-backed LLM-as-a-Judge `LockoutSafetyEvaluator`.
  - Log both candidate runs directly to Microsoft Foundry Evaluations (`meridian-rag-gpt-4.1` and `meridian-rag-gpt-4.1-mini`) for side-by-side comparison and audit trails.
  - Verify fabrication and safety-omission detection live via `--inspect-custom` (Grounded P1-Critical answer vs. synthetic `450 PSI` / nonexistent `[SOP-P14#sec-9]` / missing `MCC-14` probe vs. out-of-scope `Generator G-99` abstention).
- [`meridian_golden_eval.jsonl`](./meridian_golden_eval.jsonl) — Six-row golden RAG evaluation dataset spanning Pump P-14, Compressor C-05, Bypass Valve V-09, a 118 PSI pressure boundary edge case, and an out-of-scope Backup Diesel Generator G-99 abstention row.
- [`lockout_safety.prompty`](./lockout_safety.prompty) — Structured 1-to-5 prompt-based LLM-as-a-Judge rubric grading P1-Critical lockout-tagout, zero-pressure verification, and cooldown safety compliance.
- [`.env.example`](./.env.example) — Zero-secret environment configuration template (`FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_RESOURCE_NAME`, `AZURE_SEARCH_ENDPOINT`, deployment names; zero API keys).
- [`notes.md`](./notes.md) — Concise Exam AI-103 Objectives D2.4 & D1.14 study sheet, evaluator decision matrix, and multi-metric scorecard reference.

## Quick Start

1. Sign in to Azure CLI with Microsoft Entra ID (required when `disableLocalAuth` is enforced):
   ```bash
   az login
   ```
2. Install Python dependencies with `uv` (or `pip`):
   ```bash
   uv add azure-ai-evaluation azure-ai-projects azure-identity openai azure-search-documents python-dotenv
   ```
3. Copy `.env.example` to `.env` and populate your Microsoft Foundry project endpoint, Foundry resource name, Azure AI Search endpoint, and model deployment names (`gpt-4.1`, `gpt-4.1-mini`, `text-embedding-3-large`).
4. Place `meridian_golden_eval.jsonl` at `apps/data/meridian_golden_eval.jsonl` and `lockout_safety.prompty` at `apps/prompts/lockout_safety.prompty` (or run from your project root with matching relative paths), then execute the full side-by-side evaluation and Foundry upload:
   ```bash
   uv run python apps/eval_rag.py
   ```
5. Verify custom code and prompt evaluators against the synthetic fabrication and missing-lockout probe:
   ```bash
   uv run python apps/eval_rag.py --inspect-custom
   ```

## Security & RBAC Reminder

Never commit real `.env` files, tenant IDs, subscription IDs, or API keys to source control. Use keyless `DefaultAzureCredential` with Microsoft Entra ID RBAC (`Azure AI User`, `Search Index Data Reader`), and ensure the Microsoft Foundry project's Managed Identity holds `Storage Blob Data Contributor` on its backing storage account so `evaluate(..., azure_ai_project=...)` logs evaluation artifacts cleanly into Microsoft Foundry Evaluations.
