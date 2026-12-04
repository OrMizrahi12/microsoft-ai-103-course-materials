# Lesson 8.2 Study Notes — Semantic, Hybrid & Vector Search Grounding Connected to Agents

**Course:** Microsoft Exam AI-103 — Developing AI Apps and Agents on Azure  
**Exam Objectives:** D5.2, D5.4, D5.5, D1.3, D1.11

---

## 1. Live 4-Mode Retrieval Benchmark (5 Meridian Golden Queries)

Measured live on `idx-meridian-multimodal-iq` (`7` multimodal chunks, `text-embedding-3-large` `3,072` dims, Azure AI Search Free SKU + Semantic Ranker Free tier):

| Mode | Top-1 Accuracy | Recall@3 | MRR | Mean Reranker (0–4) | Avg Latency |
|---|---:|---:|---:|---:|---:|
| 1. Keyword (BM25) | 2/5 (40%) | 100% | 0.700 | n/a | 324 ms |
| 2. Pure Vector (HNSW) | 3/5 (60%) | 100% | 0.800 | n/a | 299 ms |
| 3. Hybrid (BM25 + Vector RRF) | 4/5 (80%) | 100% | 0.900 | n/a | 303 ms |
| **4. Hybrid + Semantic Ranker L2** | **5/5 (100%)** | **100%** | **1.000** | **2.284** | **288 ms** |

### Why Hybrid + Semantic Ranker L2 Won (`Q5` Procedural Lift)
- On the procedural isolation query (`Q5`), BM25, Pure Vector, and Hybrid RRF all ranked `02_scanned_inspection_sheet_p14.png` `#1`.
- Enabling `QueryType.SEMANTIC` with `meridian-semantic-config` (`title`, `chunk` + `ocr_text`, `equipment_tags`), `query_caption="extractive"`, and `query_answer="extractive|count-2"` evaluated full passage meaning with the L2 cross-encoder and promoted `01_meridian_pump_p14_sop.pdf` (`SOP-104`) to `#1` (`reranker=2.26`, `answer_score=0.914`).

---

## 2. Vector Tuning & Safety Filtering (Objective D5.4)

### `VectorFilterMode.PRE_FILTER` vs `VectorFilterMode.POST_FILTER`
- OData predicate: `loto_required eq true and severity eq 'CRITICAL'` with `k_nearest_neighbors=3`.
- **`PRE_FILTER`:** Applies the OData filter bitmap *before* HNSW graph traversal -> returns **`3/3`** compliant hits (`272 ms` benchmark / `982 ms` audit).
- **`POST_FILTER`:** Runs unconstrained HNSW first and discards non-matching neighbors afterward -> dropped to **`1/3`** compliant hits (`316 ms` benchmark / `218 ms` audit) because two top vector neighbors were non-lockout gauge photos.
- **Exam Rule:** Always use `PRE_FILTER` for strict RBAC, tenant-isolation, or safety/LOTO filters where losing compliant recall is unacceptable.

### HNSW vs Exhaustive KNN
- Dual vector profiles sharing integrated `oai-embed-large` (`3,072` dims): `hnsw-meridian-iq` (`hnsw-algo`, approximate) and `exhaustive-knn-meridian-iq` (`exhaustive-knn-algo`, brute-force exact cosine).
- Live parity check: `Top-3 Exact Parity = True` (`HNSW=349 ms` vs `KNN=232 ms` in benchmark; `HNSW=330 ms` vs `KNN=395 ms` in audit).
- **Exam Rule:** Use **HNSW** for low-latency production scale; toggle `exhaustive=True` on small indexes or offline ground-truth recall validation.

---

## 3. Agentic Grounding (Objective D5.5)

- `MeridianFoundryIQAgent v2` on `gpt-4.1-mini` (`8,405 ms`) connects through `AIProjectClient` + keyless `search-meridian-connection` using `AzureAISearchTool` configured with:
  - `query_type=AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID`
  - `top_k=4`
- Returns **`4` verifiable multimodal `url_citation` annotations**:
  1. `01_meridian_pump_p14_sop.pdf` (`MCC-4B-P14`)
  2. `02_scanned_inspection_sheet_p14.png` (`P14-MS-09`, `82°C` from scanned image OCR)
  3. `05_radio_dispatch_transcript.json`
  4. `06_video_inspection_log.md` (Segment 2 dimmer amber emergency lighting & illuminated warning beacon)

---

## 4. Relevance Monitoring & Drift Gate (Objective D1.11)

- Re-runs the golden query set live against the saved Hero manifest baseline:
  - `Top-1`: `5/5 (100%)` · `Recall@3`: `100%`
  - `MRR`: `1.000` (threshold `>= 0.90`, delta `+0.000`)
  - `Mean Reranker`: `2.284` (threshold `>= 2.00`, delta `+0.000`)
  - `p95 Latency`: `1,038 ms` (threshold `< 2,500 ms`)
- **Exam Rule:** Track Top-1, Recall@3, MRR, mean `@search.reranker_score`, and p95 latency against a golden query set after any chunking, embedding, skillset, or semantic-config update.

---

## 5. Exam AI-103 Retrieval Decision Matrix (Objective D1.3)

| Pattern | Azure Mechanism | When to Choose on Exam AI-103 |
|---|---|---|
| BM25 vs Pure Vector | Lexical TF-IDF vs Cosine HNSW (`VectorizableTextQuery`) | Combine both via **Hybrid RRF** whenever queries mix exact part SKUs and semantic paraphrases |
| Hybrid + Semantic Ranker | RRF + L2 cross-encoder + `query_caption`/`query_answer` | Default when Top-1 accuracy, procedural ranking, and extractive citations drive RAG quality |
| `VectorFilterMode.PRE_FILTER` | OData bitmap applied before HNSW traversal | Mandatory for strict RBAC, multi-tenant, or LOTO safety filters to preserve full recall |
| HNSW vs Exhaustive KNN | Approximate graph (`hnsw-algo`) vs exact scan (`exhaustive-knn-algo`) | HNSW for production scale; Exhaustive KNN for small corpora or recall-parity audits |
| `AzureAISearchTool` | `AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID` + keyless connection | Ground Microsoft Foundry Agents with server-side hybrid semantic search and `url_citation` provenance |

---

## 6. Five Key Terms to Remember

1. **Hybrid Search with RRF** — Reciprocal Rank Fusion merging lexical BM25 and dense vector lists into one unified ranking.
2. **Semantic Ranker L2** — Cross-encoder reranking on a `0–4` scale (`@search.reranker_score`) with extractive captions and extractive answers.
3. **`VectorFilterMode.PRE_FILTER`** — Evaluates OData filter predicates before HNSW traversal so strict filters keep full recall.
4. **HNSW vs Exhaustive KNN** — Trades approximate hierarchical graph speed against exact brute-force nearest-neighbor scoring.
5. **`VECTOR_SEMANTIC_HYBRID` on `AzureAISearchTool`** — Keyless Foundry IQ grounding returning verifiable `url_citation` annotations inside a Foundry Agent.
