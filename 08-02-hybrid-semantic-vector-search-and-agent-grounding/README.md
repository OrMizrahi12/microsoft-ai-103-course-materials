# Lesson 8.2 — Semantic, Hybrid & Vector Search Grounding Connected to Agents

Hands-on reference materials for **Microsoft Exam AI-103: Developing AI Apps and Agents on Azure** (Objectives **D5.2**, **D5.4**, **D5.5**, **D1.3**, and **D1.11**).

## Included Files

- `meridian_retrieval_benchmark.py` — End-to-end 4-stage keyless Python pipeline comparing all four Azure AI Search retrieval modes and wiring the winning mode into a live Microsoft Foundry Agent:
  1. **In-Place Free-Tier Index Upgrade** (`ensure_index_semantic_and_knn_ready`) — upgrades `idx-meridian-multimodal-iq` in place (respecting the Free SKU 3-index limit) by adding filterable `severity`, registering `ExhaustiveKnnAlgorithmConfiguration` + `exhaustive-knn-meridian-iq` alongside `hnsw-meridian-iq` (both sharing integrated `oai-embed-large`, 3,072 dims), and attaching `meridian-semantic-config` (`title`, `chunk` + `ocr_text`, `equipment_tags`).
  2. **4-Mode Retrieval Benchmark** (`run_four_mode_benchmark`) — benchmarks 5 Meridian golden queries across BM25 (`40%` Top-1, `MRR 0.700`, `324 ms`), Pure Vector HNSW (`60%`, `MRR 0.800`, `299 ms`), Hybrid RRF (`80%`, `MRR 0.900`, `303 ms`), and Hybrid + Semantic Ranker L2 (`100%` Top-1, `5/5`, `MRR 1.000`, mean reranker `2.284`, `288 ms`), including `Q5` procedural lift (`01_meridian_pump_p14_sop.pdf` promoted to `#1`, reranker `2.26`, answer score `0.914`), `VectorFilterMode.PRE_FILTER` (`3/3`, `272 ms`) vs `POST_FILTER` (`1/3`, `316 ms`), and HNSW (`349 ms`) vs Exhaustive KNN (`232 ms`) exact Top-3 parity.
  3. **Foundry Agent Grounding** (`run_foundry_agent_grounding`) — creates `MeridianFoundryIQAgent v2` on `gpt-4.1-mini` via `AIProjectClient` using `AzureAISearchTool` with `AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID` and `top_k=4` over keyless `search-meridian-connection`, returning 4 multimodal `url_citation` files (`8,405 ms`) with every safety fact verified.
  4. **Benchmark Manifest** (`assets/retrieval_benchmark_manifest.json`) capturing full live scores, timings, and citations (`22.7s` live, `VERDICT: PASS`).
- `meridian_relevance_audit.py` — Controlled live Relevance Monitoring & Regression Audit for Objective **D1.11** verifying `disableLocalAuth=True`, Free Search & Free Semantic SKUs (`$0/mo`), golden-query regression & drift gates (`Top-1=5/5`, `Recall@3=100%`, `MRR=1.000`, `Reranker=2.284`, drift deltas `+0.000`, `p95=1,038 ms < 2,500 ms`), `PRE_FILTER` (`3/3`) vs `POST_FILTER` (`1/3`) safety recall, HNSW (`330 ms`) vs Exhaustive KNN (`395 ms`) exact Top-3 parity, and the Exam AI-103 decision matrix (`12.5s` live, `RELEVANCE AUDIT: PASS`).
- `.env.example` — Keyless Microsoft Entra ID environment template (`AZURE_SEARCH_ENDPOINT`, `AZURE_SEARCH_INDEX_NAME`, `FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_MODEL_DEPLOYMENT`, `SEARCH_CONNECTION_NAME`). Zero API keys required.
- `assets/dashboard.html` — 4-card visual proof dashboard built from live Hero and Audit outputs.
- `assets/retrieval_benchmark_manifest.json` & `assets/relevance_audit.json` — Recorded live run artifacts from the lesson demonstration.
- `notes.md` — Exam AI-103 study guide covering D5.2, D5.4, D5.5, D1.3, and D1.11, live benchmark metrics, decision matrix, and five key terms.

## Quickstart (Keyless Entra ID)

1. Install Python dependencies in your virtual environment:

   ```bash
   uv pip install "azure-search-documents>=12.1.0" "azure-ai-projects>=2.11.0" "openai>=3.62.2" "azure-identity" python-dotenv
   ```

2. Sign in with Azure CLI and configure `.env` from `.env.example`:

   ```bash
   az login
   cp .env.example .env
   ```

   Ensure your Microsoft Entra ID identity holds **Search Index Data Reader**, **Search Service Contributor**, and **Azure AI User** roles on your Azure AI Search and Microsoft Foundry resources (`disableLocalAuth=true`).

3. Run the 4-mode benchmark + Foundry Agent grounding script and the D1.11 relevance audit:

   ```bash
   uv run python meridian_retrieval_benchmark.py
   uv run python meridian_relevance_audit.py
   ```

## Security & Cost Hygiene

- **Zero API keys in code:** All `SearchClient`, `SearchIndexClient`, and `AIProjectClient` calls authenticate via `DefaultAzureCredential` (`disableLocalAuth=true` on Foundry, keyless `search-meridian-connection` project connection).
- **$0.00/day idle cost:** Uses Azure AI Search Free SKU (`$0/mo`, 3-index limit preserved via in-place upgrade) + Semantic Ranker Free tier (`1,000` queries/mo, `$0/mo`) and pay-per-use `gpt-4.1-mini` / `text-embedding-3-large` deployments.
