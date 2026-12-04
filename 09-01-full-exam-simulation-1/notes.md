# Study Notes — Lesson 9.1: Full Exam AI-103 Simulation #1 (50 Questions)

**Exam Coverage:** All 5 official **Microsoft Exam AI-103** blueprint domains (`D1`–`D5`) weighted strictly to the April 16, 2026 study guide (`14` Domain 1 · `16` Domain 2 · `7` Domain 3 · `6` Domain 4 · `7` Domain 5 · Passing Score: **`>= 700 / 1000`**).

---

## 1. The 3-Step Constraint-First Dissection Method

Real Pearson VUE Exam AI-103 scenarios pack multiple overlapping mandates — residency, keyless security, latency SLA, token economics, and exact Python SDK v2 symbols — into one prompt. Apply this repeatable three-step workflow on every question:

1. **Lock onto constraint keywords first:** Circle residency boundaries (`EU`, `Data Zone`), auth rules (`disableLocalAuth=true`, zero API keys, Private Endpoints), load shape (`82% steady` vs `bursty weekday`), and exact modality/format needs (`alpha=0`, `barge-in`, `embedded bar charts`).
2. **Match the exact Azure AI service, SKU, or Python SDK v2 symbol:** Anchor to concrete GA APIs (`AIProjectClient.get_openai_client()`, `responses.parse(..., text_format=...)`, `PromptAgentDefinition`, `VectorFilterMode.PRE_FILTER`, `estimate_field_source_and_confidence=True`).
3. **Eliminate every distractor that violates even one constraint:** One broken rule — a hardcoded API key, a Global SKU on an EU prompt, a User-Prompt shield on an indirect PDF attack, or a `method="extract"` field on a video analyzer — disqualifies that option immediately.

---

## 2. Five High-Yield Exam AI-103 Decision Matrices

### Domain 1 — Plan & Manage (`25–30%`, `Q01–Q14`)

| Scenario / Constraint | Winning Pattern | Classic Distractor Trap |
|---|---|---|
| Dev/Prod isolation + centralized governance (`D1.5`) | Separate **Foundry projects** under one governed Foundry resource with project-scoped Entra ID connections | Shared project with `.env` API keys or raw SAS tokens |
| Zero API keys + least privilege + private traffic (`D1.12`) | **Managed Identity** (`Azure AI User` / `Cognitive Services OpenAI User`) + **`disableLocalAuth=true`** + **Private Endpoints / Private DNS** | `Owner` / `Contributor` roles, IP allowlists over public access, or rotating API keys in Key Vault |
| `82%` steady 24/7 EU traffic + strict `p99` SLA + `3x` storms (`D1.6`) | **Data Zone Provisioned Throughput Units (EU PTU)** + **Spillover** to **Data Zone Standard (EU)** | `Global Standard` (breaks EU residency, no SLA) or `Global PTU` sized for peak |
| Bursty weekday EU traffic + zero overnight load + zero fixed fees (`D1.6`) | **Data Zone Standard (EU)** pay-as-you-go per token | `Data Zone PTU` or 24/7 Managed Compute GPU VMs (fixed hourly billing) |
| Hidden white-on-white instructions in vendor PDFs (`D1.13`) | **Prompt Shields for Document attacks** (indirect prompt injection / XPIA) + Groundedness Detection | User Prompt attack shield only, Violence/Hate severity filters, or `temperature=0` |
| `60,000` short ticket titles/hr, `< 250ms`, lowest cost (`D1.1`) | **SLM / mini deployment** (`Phi-4-mini`, `gpt-4o-mini`) + structured outputs | Frontier reasoning model at high effort (slow + costly hidden reasoning tokens) |
| CI/CD passwordless deployment + quality regression gate (`D1.8`) | 1. Entra ID Federated Credential (OIDC) -> 2. `azure/login` -> 3. `microsoft/ai-agent-evals` -> 4. Fail PR or promote versioned agent/Bicep | Deploying before evaluating or storing plain-text client secrets |

### Domain 2 — Generative AI & Agents (`30–35%`, `Q15–Q30`)

| Scenario / Constraint | Winning Pattern | Classic Distractor Trap |
|---|---|---|
| Invoke deployed model in Foundry SDK v2 (`D2.6`) | `project_client.get_openai_client()` -> `openai_client.responses.create(...)` | Fabricated `create_legacy_agent_client` or storage clients |
| `100%` schema-valid Pydantic JSON (`D2.13`) | `openai_client.responses.parse(..., text_format=IncidentTicket)` -> `resp.output_parsed` | Plain prompting or invented `system_hint` / `regex_mask` parameters |
| Multi-turn state + reasoning depth (`D2.13`) | `previous_response_id` + `reasoning={"effort": "low"|"medium"|"high"}` | Resending full CSV transcripts or setting unsupported `temperature` on reasoning models |
| Return tool output to Responses API (`D2.3`) | `{"type": "function_call_output", "call_id": item.call_id, "output": json.dumps(...)}` | Invented keys (`assistant_reply`, `tool_schema_id`) |
| Declarative vs containerized Python middleware agents (`D2.7`) | Declarative: `PromptAgentDefinition` + `agents.create_version(...)`; Custom Python middleware: **Hosted Agent** | Trying to run arbitrary Python middleware inside a declarative Prompt Agent |
| Standardized tool discovery vs cross-org agent delegation (`D2.9`, `D2.10`) | **MCP** (agent-to-tool, Foundry Toolboxes) vs **A2A** (agent-to-agent via `/.well-known/agent-card.json`) | Confusing MCP with A2A or duplicating tool schemas across repos |
| Semi-autonomous mutating actions + loop protection (`D2.11`) | Per-tool MCP `require_approval` (`never` for read, `always` for mutating) + step/recursion caps & timeouts | Polite system-prompt instructions (probabilistic, not a hard gate) |
| Parallel specialist analysis + deterministic invariants (`D2.10`, `D2.14`) | **Concurrent Fan-Out / Fan-In** + **Hybrid LLM & deterministic rules** with bounded `max_iterations` reflection | Sequential pipeline (triples latency) or unbounded `while True` loop |
| Agent tracing & trajectory diagnosis (`D2.12`, `D2.15`) | `configure_azure_monitor` + `get_application_insights_connection_string()` + **Intent Resolution / Tool Call Accuracy / Task Adherence** + OTel span trees | Raw HTTP byte counts or Fluency score alone |

### Domain 3 — Computer Vision & Multimodal (`10–15%`, `Q31–Q37`)

| Scenario / Constraint | Winning Pattern | Classic Distractor Trap |
|---|---|---|
| Pixel-locked mask inpainting (`D3.3`) | `gpt-image-1.5` RGBA PNG mask: **`alpha=0` (transparent) = edit region**, `alpha=255` = preserved pixels | Flipping `alpha=255` as editable or supplying JPEG (no alpha channel) |
| Async Sora video generation (`D3.2`, `D3.4`) | `POST /openai/v1/video/generations/jobs` -> poll until `status == "succeeded"` | Fabricated synchronous `sync_mp4` endpoint |
| WCAG accessibility descriptions (`D3.9`) | Concise `alt` attribute (`< ~125 chars`, no `"Image of"`) + dedicated `extended_description` for axes/trends | Stuffing 600 words into `alt` or exposing raw `IMG_4821` filenames |
| Video analyzer fields & cross-segment reasoning (`D3.12`) | `method="generate"` or `method="classify"` + **Pro mode** (`config.workflow="agentic"`) | `method="extract"` (valid for text/document analyzers only, fails video schema validation) |
| Visual Indirect Prompt Injection / Visual XPIA (`D3.15`) | 1. Content Safety Image API -> 2. OCR text extraction -> 3. Prompt Shields Document Attack -> 4. Block/quarantine | Screening after agent action or skipping OCR before Prompt Shields |
| Generated image provenance & visual policy (`D3.16`) | Preserve **C2PA Content Credentials** + Content Safety Image API & visual policy classifier | Stripping C2PA metadata or relying on filename renames |

### Domain 4 — NLP & Speech (`10–15%`, `Q38–Q43`)

| Scenario / Constraint | Winning Pattern | Classic Distractor Trap |
|---|---|---|
| Deterministic pre-LLM PII scrubbing (`D4.2`) | `TextAnalyticsClient.recognize_pii_entities(...)` -> `results[0].redacted_text` | `analyze_sentiment`, `extract_key_phrases`, or `detect_language` |
| Deterministic Language tools for Foundry agents (`D4.1`) | Managed **`language-mcp`** server over Entra ID (zero custom REST proxy) | Building a custom hardcoded-key REST wrapper or training a 70B LLM |
| Bulk multi-page Word/PDF translation + exact glossary (`D4.3`) | **Azure Translator Document Translation** over Blob Storage + custom **TSV / XLIFF glossary** | Sending 8,000 manuals through a frontier reasoning model (strips layout, spikes cost) |
| Long async recordings + exact pronunciation (`D4.5`) | **Batch / Fast Transcription** with speaker diarization + **SSML** (`phoneme`, `say-as`, `break`, `prosody`) neural speech synthesis + **`speech-mcp`** | Replaying 90-minute audio over a live mic or 2.5x speed playback |
| Noisy full-duplex voice agent with barge-in (`D4.6`) | **Voice Live API** WebSocket (`azure_semantic_vad` + `response.cancel`) + **Custom Speech** acoustic/language model | Cascaded batch pipeline (seconds of lag, no mid-sentence interruption) |
| Multilingual mid-call language switching + vocal identity (`D4.8`) | **Azure Live Interpreter API v2** (continuous language ID + **Personal Voice** preservation) | Fixed `en-US` recognizer or offline Document Translation |

### Domain 5 — Information Extraction (`10–15%`, `Q44–Q50`)

| Scenario / Constraint | Winning Pattern | Classic Distractor Trap |
|---|---|---|
| Ordered Foundry IQ multimodal RAG skillset (`D5.4`) | 1. `OcrSkill` -> 2. `MergeSkill` -> 3. `SplitSkill` -> 4. `AzureOpenAIEmbeddingSkill` + `indexProjections` | Embedding or projecting before OCR and splitting |
| Keyless `WebApiSkill` + hyphenated `chunk_id` (`D5.3`) | `auth_resource_id` (`authResourceId`) + `analyzer_name="keyword"` on `chunk_id` | Hardcoded function key or `standard.lucene` analyzer (splits hyphenated IDs) |
| Exact part codes (`TR-8842-B`) + conceptual RAG (`D5.5`) | `AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID` (BM25 + HNSW + RRF + L2 Semantic Ranker) | `SIMPLE` (misses semantics) or pure `VECTOR` (misses exact serial codes) |
| Multi-tenant filtered vector recall starvation (`D5.2`) | **`VectorFilterMode.PRE_FILTER`** (filters by `department_id` before HNSW traversal) | `POST_FILTER` (global top-k drops small tenants) or removing tenant filter (data leak) |
| Multi-vendor scanned invoices + `< 0.85` review (`D5.6`) | **Document Intelligence `prebuilt-invoice`** (or **Custom Neural** for extra varied-layout fields) + confidence routing | Custom Template model (requires fixed visual coordinates) |
| Embedded charts/photos semantic RAG Markdown (`D5.7`) | **Azure Content Understanding** (`prebuilt-documentSearch` or custom analyzer) | Document Intelligence `prebuilt-read` or `pypdf` (literal text only, ignores chart trends) |
| Clickable PDF polygon provenance + confidence (`D5.8`) | `ContentAnalyzerConfig(return_details=True, estimate_field_source_and_confidence=True)` | Fabricated flags disabling source spans or confidence scores |

---

## 3. Five Exam-Day Habits Confirmed

1. **Match SKU to Load & Residency:** Steady SLA -> Data Zone PTU + Standard Spillover; bursty EU -> Data Zone Standard.
2. **Lock Down Agents Keylessly:** `DefaultAzureCredential` + `disableLocalAuth=true` + MCP (tools) vs A2A (remote agents) + per-tool HITL approval rules.
3. **Guard Multimodal Pipelines:** `alpha=0` inpainting masks, `generate`/`classify` video analyzers, and Image Safety -> OCR -> Document Prompt Shields for Visual XPIA.
4. **Pick Deterministic NLP & Full-Duplex Speech:** Pre-LLM `recognize_pii_entities`, hosted `language-mcp`, and Voice Live API + Custom Speech for noisy barge-in agents.
5. **Enforce Extraction Precision:** `VectorFilterMode.PRE_FILTER`, `keyword`-analyzed `chunk_id`, and Content Understanding with `estimate_field_source_and_confidence=True` whenever embedded charts and polygon audit trails matter.
