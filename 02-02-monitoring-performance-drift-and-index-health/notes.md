# Exam AI-103 Study Notes — Objectives D1.10 & D1.11

## D1.10: Monitor Model Performance, Drift, Safety Events & Grounding Quality
- **Diagnostic Settings are mandatory for log retention:** Platform logs are not retained in Log Analytics until you configure a Diagnostic Setting targeting a workspace.
- **Foundry / Azure OpenAI Diagnostic Categories:**
  - `RequestResponse` — HTTP status codes (`200`, `400`, `429`, `5xx`), operation names (`create-response`, `embeddings_create`), and `DurationMs` for p50/p95 latency.
  - `AzureOpenAIRequestUsage` — Per-request `promptTokens`, `generatedTokens`, `timeToFirstTokenMs` (TTFT), and `timeToLastTokenMs` (TTLT) inside `parse_json(properties_s)`.
  - `Audit` — Control-plane security and RBAC events.
  - `Trace` — Runtime diagnostics and detailed error context.
  - `AllMetrics` — Multi-dimensional numerical series (`Azure OpenAI Requests`, `Normalized Time to First Byte`, `Time Between Token`, `Latency`) splittable immediately by `ModelDeploymentName` or status code in Azure Monitor Metrics without writing KQL.
- **Safety Events:** Content-filter and Prompt Shield blocks appear automatically as HTTP `400` rows in `RequestResponse` (and `content_filter` / `ResponsibleAIPolicyViolation` signals in `properties_s`) with zero custom logging code.
- **Model & Grounding Drift:** Operational metrics detect latency spikes, throttling (`429`), and token-ratio shifts; detecting silent accuracy or citation drops requires pairing operational telemetry with **continuous evaluations** over sampled production prompts in Microsoft Foundry.

## D1.11: Monitor Data Ingestion Quality, Search Index Health & Relevance Performance
- **Azure AI Search Diagnostic Categories:**
  - `OperationLogs` — Query executions (`Query.Search`), indexer status checks (`Indexers.Status`), and indexing runs (`Indexing.Index`), including status codes and `DurationMs`.
  - `AllMetrics` — Search latency, throttled queries, and document/storage utilization.
- **Keyless Managed Identity Ingestion:** Grant your Search service's System-Assigned Managed Identity **Storage Blob Data Reader** on the Blob Storage account and connect the data source with `ResourceId=<storage-account-arm-id>;` (zero storage keys).
- **Resilient Indexer Error Isolation (`maxFailedItems`):**
  - Setting `max_failed_items = -1` (and `max_failed_items_per_batch = -1`) lets healthy documents finish indexing into the search index even when a corrupt or unsupported file lands in Blob Storage.
  - The indexer records `Partial success` in **Execution history** and surfaces the exact failing document URL and HTTP status code (e.g., `400`) for targeted remediation. Always pair this with `OperationLogs` alerts so partial failures never go unnoticed.
- **Search Relevance & Zero-Hit Drift:**
  - Monitor BM25 `@search.score` distributions, query latency, and **zero-hit query rates** (probes or production queries returning 0 documents). Rising zero-hit rates expose missing manuals, broken indexers, or vocabulary drift before downstream RAG grounding degrades.
- **Proactive Alerting:** Configure an Azure Monitor **Scheduled Query Alert Rule** over `log-meridian-ai103` (e.g., `Table rows > 5` on `HTTP >= 400 or DurationMs > 5000`, evaluated every 5 minutes over a 15-minute window) and attach an **Action Group** for email, Teams, or webhook automation.

## Extra Practice Checklist
1. Add a fourth SOP file to `fieldops-sops`, run `ixr-meridian-sops`, and verify `Documents` increments in `idx-meridian-sops`.
2. Add a probe for the new SOP to `telemetry_health_dashboard.py` and confirm it transitions from `NO_HITS -> Relevance Gap` to a positive BM25 score.
3. Attach an email or webhook Action Group to `alert-meridian-ai-latency-and-errors` and test alert delivery against a synthetic HTTP 400 query spike.
