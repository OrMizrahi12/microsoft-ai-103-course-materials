# Exam AI-103 Study Notes — Objective D2.2: Production RAG Pipelines in Python Apps

## 1. Document Chunking Strategy

| Strategy | Behavior | Live Meridian SOP Result | When to Choose |
|---|---|---|---|
| **Fixed-Size Sliding Window** (`420` chars, `60` overlap) | Cuts raw text on fixed character offsets | `19` chunks · `15` mid-sentence splits · `10` severed headings | Quick baseline only; risks splitting safety limits from procedures |
| **Section-Aware / Heading-Aware** (`^## sec-\d+:`) | Splits on semantic Markdown headings and tracks `citation_id` + `doc_key` | `9` clean chunks · `0` splits · `0` severed headings | Production SOPs, runbooks, policies, and technical manuals |

- Always sanitize Azure AI Search document keys (`id`) to allowed characters (`SOP-P14__sec-1`) while storing human-readable citations (`SOP-P14#sec-1`) in a dedicated `citation_id` field (`filterable=True`, `searchable=True`, `retrievable=True`).

## 2. Vector Embeddings & HNSW Indexing (Azure AI Search)

- **Embedding Model:** `text-embedding-3-large` outputs **3,072-dimensional** float vectors (`vector_search_dimensions=3072`).
- **Keyless Client Pattern:** Use `AIProjectClient.get_openai_client()` for Foundry Responses API chat calls and `project_client.get_openai_client(base_url=f"https://{foundry_resource}.services.ai.azure.com/openai/v1/")` for OpenAI v1 embeddings, both backed by one `DefaultAzureCredential`.
- **Index Schema (`SearchIndex`):**
  - `content_vector`: `SearchFieldDataType.Collection(SearchFieldDataType.Single)`, `searchable=True`, `vector_search_dimensions=3072`, `vector_search_profile_name="vprof-meridian-hnsw"`.
  - `VectorSearch`: bind `HnswAlgorithmConfiguration(name="algo-hnsw-cosine", parameters=HnswParameters(metric="cosine"))` to `VectorSearchProfile(name="vprof-meridian-hnsw", algorithm_configuration_name="algo-hnsw-cosine")`.
  - **Free SKU (`$0/mo`)** supports up to 3 indexes and 50 MB total storage/vector quota.

## 3. Retrieval Modes & Reciprocal Rank Fusion (RRF)

| Mode | `search_client.search(...)` Arguments | Strengths & Exam Nuance |
|---|---|---|
| **Keyword (BM25)** | `search_text=query` | Exact part numbers (`P-14`, `PRV-140`, `MCC-14`); can miss semantic phrasing ties |
| **Vector (HNSW kNN)** | `vector_queries=[VectorizedQuery(...)]` | Strong semantic similarity; can under-rank exact equipment identifiers |
| **Hybrid (BM25 + kNN RRF)** | Both `search_text` and `vector_queries` | Azure AI Search automatically fuses both ranked lists via **Reciprocal Rank Fusion (RRF)** — default production choice |

## 4. Context Budgeting, Verified Citations & Fail-Closed Guardrails

1. **Deterministic Token Budgeting:** Count each retrieved block with `tiktoken.get_encoding("o200k_base")` and pack only while `used + toks <= max_tokens` (`900` tokens). Overflow hits go to `trimmed` instead of inflating latency or truncating unpredictably.
2. **Deterministic Grounded Synthesis:** Call `chat_client.responses.create(...)` at `temperature=0.0` with a strict system prompt requiring answers solely from `CONTEXT`, exact inline `[SOP-...#sec-...]` citations, and zero invented values.
3. **Programmatic Citation Verification:** Extract every cited ID in Python via regex and verify membership in `allowed = {c["citation_id"] for c in packed}`. Reject or flag any citation not present in the retrieved set.
4. **Strict Out-of-Scope Abstention:** When retrieved context lacks the requested asset (e.g., `Turbine X-99`), the model must reply solely with `INSUFFICIENT_EVIDENCE: ...` instead of borrowing limits from unrelated chunks (e.g., `Compressor C-05`'s 38 PSI lube oil limit).

## 5. Exam D2.2 Decision Matrix: App-Managed RAG vs. Foundry-Managed Knowledge

- **Choose Application-Managed RAG** (`azure-search-documents` + Responses API) when you need full control over custom heading-aware chunking, metadata filtering, Hybrid RRF ranking, explicit `tiktoken` token budgets, and custom Python citation verification.
- **Choose Foundry-Managed Knowledge** (File Search / Foundry IQ agentic retrieval) when you want managed chunking, hosted vector stores, and faster onboarding while trading away fine-grained pipeline control.
