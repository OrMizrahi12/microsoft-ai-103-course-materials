# Study Notes — Lesson 8.1: Multimodal Ingestion, OCR & Enrichment Skillsets in Foundry IQ (Azure AI Search)

**Exam AI-103 Coverage:** Domain 5 — Objectives **D5.1** (Multimodal Content Ingestion), **D5.3** (Built-In & Custom AI Enrichment Skillsets), and **D5.4** (RAG Ingestion Pipeline, Integrated Vectorization, Index Projections & Incremental Change Tracking).

---

## 1. End-to-End Keyless Ingestion Architecture

1. **Multimodal Source Corpus (D5.1):** Six heterogeneous files (`834.0 KB`) uploaded to Azure Blob Storage keyless via `DefaultAzureCredential`:
   - `01_meridian_pump_p14_sop.pdf` — Two-page SOP PDF containing both selectable text and an embedded gauge photo
   - `02_scanned_inspection_sheet_p14.png` — Image-only scanned inspection sheet (seal kit code `P14-MS-09` exists strictly as pixels)
   - `03_pump_p14_gauge_photo.png` — Live equipment gauge PNG
   - `04_pump_p14_diagram.png` — Plant engineering diagram PNG
   - `05_radio_dispatch_transcript.json` — Field audio transcript JSON
   - `06_video_inspection_log.md` — Video inspection log Markdown
2. **Keyless Managed Identity Wiring:**
   - Blob data source uses `ResourceId=/subscriptions/<id>/resourceGroups/.../storageAccounts/<account>` (no storage account keys or SAS tokens).
   - Skillset attaches Microsoft Foundry via `AIServicesAccountIdentity(subdomain_url=FOUNDRY_COGNITIVE_ENDPOINT)` with `disableLocalAuth=True`.
   - Search System-Assigned Managed Identity holds three least-privilege RBAC roles: **Storage Blob Data Reader**, **Cognitive Services User**, and **Cognitive Services OpenAI User**.
3. **Built-In Enrichment DAG (D5.3 + D5.4):**
   - Indexer sets `IndexingParametersConfiguration(image_action="generateNormalizedImages")` so Azure AI Search cracks embedded PDF images and standalone PNGs before enrichment runs.
   - `OcrSkill` (`context="/document/normalized_images/*"`, `detect_orientation=True`) extracts text straight from pixels.
   - `MergeSkill` merges native document text (`/document/content`) with OCR arrays (`/document/normalized_images/*/text`) into `/document/merged_content`.
   - `SplitSkill` chunks `/document/merged_content` into `1,000`-character pages with `150`-character overlap (`/document/pages/*`).
   - `AzureOpenAIEmbeddingSkill` embeds each page into `3,072`-dimension vectors (`text-embedding-3-large`) keyless via Managed Identity.
4. **One-to-Many Index Projections (D5.4):**
   - `SearchIndexerIndexProjection` with `IndexProjectionMode.SKIP_INDEXING_PARENT_DOCUMENTS` projects `6` source blobs into `7` child vector chunks inside `idx-meridian-multimodal-iq` (the 2-page SOP PDF splits cleanly into 2 chunks while merging `251` OCR characters from its embedded gauge photo).
   - **Exam rule:** The child index key field (`chunk_id`) **must** set `analyzer_name="keyword"`, and `parent_id` must be `filterable=True` to link child chunks back to their parent blob.
   - Integrated vectorization pairs HNSW with `AzureOpenAIVectorizer` (`3,072` dimensions) so queries can pass raw text via `VectorizableTextQuery`.
5. **Custom `WebApiSkill` Contract (D5.3):**
   - Exact HTTP JSON envelope:
     - Request: `{"values": [{"recordId": "...", "data": {"text": "...", "title": "..."}}]}`
     - Response: `{"values": [{"recordId": "...", "data": {...}, "errors": [], "warnings": []}]}`
   - Production skillset wiring: `batch_size=4`, `degree_of_parallelism=2`, and keyless Entra ID `auth_resource_id="api://meridian-fieldops-custom-skill"`.
   - Keep OCR, merging, splitting, and embeddings inside built-in skills; reserve `WebApiSkill` strictly for deterministic domain logic (asset tag extraction, PSI thresholds, LOTO flags).

---

## 2. Exam AI-103 Domain 5 Decision Matrix

| Scenario / Requirement | Recommended Foundry IQ Pattern | Key Configuration & Why |
|---|---|---|
| Scanned PNGs & PDFs with embedded photos | `image_action="generateNormalizedImages"` + `OcrSkill` + `MergeSkill` | Cracks embedded images & unifies native text + OCR text before chunking |
| One-to-many RAG chunking with vector search | `SplitSkill` (`1000/150`) + `AzureOpenAIEmbeddingSkill` + `SearchIndexerIndexProjection` | `SKIP_INDEXING_PARENT_DOCUMENTS` + `keyword` analyzer on `chunk_id` key field |
| Deterministic domain tags, compliance & LOTO rules | Custom `WebApiSkill` (`POST /enrich`) | `values`/`recordId`/`data`/`errors`/`warnings` contract + Entra `authResourceId` |
| Avoiding redundant OCR & embedding cost on re-runs | Built-in Blob Incremental Change Tracking | Tracks Blob `ETag` & `LastModified` -> `itemsProcessed=0` (`0/0` in Portal) when unchanged |

---

## 3. Verified Live Run Benchmarks

- **Multimodal Blob Upload:** `6` files (`834.0 KB`) keyless to `stmeridianai2rnjgv/meridian-multimodal-corpus`.
- **Indexer + Skillset Run:** `10,988ms` on Free SKU (`$0/mo`) -> `status=success`, `itemsProcessed=6`, `failed=0`, `7` projected vector chunks.
- **Scanned-PNG Hybrid Vector Query:** Ranked `02_scanned_inspection_sheet_p14.png` **#1** (`0.0333` RRF, `429ch` OCR in `283ms`), `01_meridian_pump_p14_sop.pdf` **#2** (`0.0328` RRF, `251ch` embedded-image OCR).
- **Custom `WebApiSkill`:** `POST /enrich` returned `HTTP 200` in `217ms` (`0` errors), flagging `5` LOTO chunks and `6` CRITICAL chunks (`VERDICT: PASS` in `25.0s`).
- **Live Incremental Audit:** Re-run finished in `4,591ms` with `itemsProcessed=0` (`0/0` Docs succeeded in Azure Portal `Indexers` blade), `7` documents (`253.57 KB` vector quota, `590.53 KB` storage) in `Indexes`, and `4` skills in `Skillsets`.

---

## 4. Five Key Terms to Remember for Exam AI-103

1. **`generateNormalizedImages`** — Indexer configuration flag that extracts embedded PDF images and normalizes standalone PNGs so `OcrSkill` can read text from pixels.
2. **`MergeSkill`** — Built-in skill combining native document text and OCR output arrays into a single unified text stream (`merged_content`) prior to chunking.
3. **`indexProjections` (`SKIP_INDEXING_PARENT_DOCUMENTS`)** — Projects one source blob into multiple child vector chunks in a target index whose key field must use `analyzer_name="keyword"`.
4. **Custom `WebApiSkill` Contract** — Batch `values` JSON schema returning matching `recordId`, `data`, `errors`, and `warnings` arrays, secured keyless via Entra ID `authResourceId`.
5. **Incremental Change Tracking** — Native Blob Storage `ETag` and `LastModified` tracking in Azure AI Search indexers so unchanged files report `itemsProcessed=0` and skip redundant OCR/embedding charges.
