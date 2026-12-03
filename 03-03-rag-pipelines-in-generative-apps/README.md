# Lesson 3.3: Implementing Production Retrieval-Augmented Generation (RAG) in Python Apps

**Course:** Microsoft Exam AI-103 — Azure AI Apps & Agents Developer  
**Exam Objective Covered:** **D2.2** (Implement retrieval-augmented generation (RAG) in an application)

## Included Files

- [`meridian_sop_rag.py`](./meridian_sop_rag.py) — Keyless Python RAG pipeline using `AIProjectClient` (`azure-ai-projects` v2), `openai` (Responses API + OpenAI v1 embeddings), `azure-search-documents`, `tiktoken` (`o200k_base`), and `DefaultAzureCredential` (zero API keys) to:
  - Contrast fixed-size character slicing (`420` chars, `60` overlap) against section-aware Markdown chunking (`## sec-` headings) with zero mid-sentence splits and zero severed headings.
  - Embed all 9 SOP sections into 3,072-dimensional vectors using `text-embedding-3-large` and upsert them into an Azure AI Search HNSW cosine vector index (`idx-meridian-sops-rag`, `vprof-meridian-hnsw` -> `algo-hnsw-cosine`).
  - Benchmark three retrieval modes live on the same query: Keyword (BM25), Vector (HNSW kNN), and Hybrid (BM25 + kNN via Reciprocal Rank Fusion / RRF).
  - Enforce an explicit `o200k_base` 900-token context-window budget (`budget_context`), generate deterministic answers (`temperature=0.0`) with `gpt-4.1-mini`, programmatically verify every inline `[SOP-...#sec-...]` citation (`verify_citations`), and fail closed with `INSUFFICIENT_EVIDENCE` on out-of-scope queries (`Turbine X-99`).
- [`sops/sop_pump_p14.md`](./sops/sop_pump_p14.md), [`sops/sop_compressor_c05.md`](./sops/sop_compressor_c05.md), [`sops/sop_valve_v09.md`](./sops/sop_valve_v09.md) — Three structured Meridian FieldOps Standard Operating Procedure manuals used for chunking, indexing, retrieval, and grounding verification.
- [`.env.example`](./.env.example) — Zero-secret environment configuration template (`FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_RESOURCE_NAME`, `AZURE_SEARCH_ENDPOINT`, deployment names; zero API keys).
- [`notes.md`](./notes.md) — Concise Exam AI-103 Objective D2.2 study sheet and architecture trade-off reference.

## Quick Start

1. Sign in to Azure CLI with Microsoft Entra ID (required when `disableLocalAuth` is enforced):
   ```bash
   az login
   ```
2. Install Python dependencies with `uv` (or `pip`):
   ```bash
   uv add azure-ai-projects azure-identity openai azure-search-documents tiktoken python-dotenv
   ```
3. Copy `.env.example` to `.env` and populate your Microsoft Foundry project endpoint, Foundry resource name, Azure AI Search endpoint, and model deployment names (`gpt-4.1-mini` and `text-embedding-3-large`).
4. Place the `sops/` folder at `apps/data/sops/` (or run from your project root with matching relative paths) and execute the full Hero RAG pipeline:
   ```bash
   uv run python meridian_sop_rag.py
   ```
5. Run the detailed per-chunk token budget, citation verification, and out-of-scope fallback inspection:
   ```bash
   uv run python meridian_sop_rag.py --inspect-guardrails
   ```

## Security Reminder

Never commit real `.env` files, tenant IDs, subscription IDs, or API keys to source control. Use keyless `DefaultAzureCredential` with Microsoft Entra ID RBAC (`Azure AI User`, `Search Index Data Contributor`, and `Search Service Contributor`) whenever local key authentication is disabled.
