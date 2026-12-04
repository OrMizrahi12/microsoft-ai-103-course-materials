# Exam AI-103 Master Decision Matrix & Final Cheat Sheet
**Certification:** Microsoft Certified: Azure AI Apps and Agents Developer Associate (`Exam AI-103: Developing AI Apps and Agents on Azure`)
**Passing Score:** `700 / 1000` · **Time Budget:** `100 minutes` (~45–60 questions including Case Studies -> `~90 sec/question` + 15-min buffer)
**Coverage:** `64 / 64` Official Study Guide Objectives (100% mapped across Sections 1–8)

---

## 1. Official 5-Domain Blueprint & Time Allocation

| Domain | Official Weight | Objectives | Est. Questions (50Q) | Priority Focus |
|---|---:|---:|---:|---|
| **D1. Plan and manage an Azure AI solution** | **25–30%** | 16 (D1.1–D1.16) | ~14 Qs | Keyless RBAC, PTU vs Standard, Prompt Shields, Cost & CI/CD |
| **D2. Implement generative AI and agentic solutions** | **30–35%** | 16 (D2.1–D2.16) | ~16 Qs | `azure-ai-projects` v2, `responses.parse`, MCP vs A2A, Workflows, OTel & Evals |
| **D3. Implement computer vision solutions** | **10–15%** | 16 (D3.1–D3.16) | ~7 Qs | `gpt-image-1.5` mask inpainting, Sora, Multimodal Q&A, CU Vision/Video, Visual XPIA |
| **D4. Implement text analysis solutions** | **10–15%** | 8 (D4.1–D4.8) | ~6 Qs | Azure AI Language PII/MCP, Translator Glossaries, Speech, Voice Live API, Live Interpreter |
| **D5. Implement information extraction solutions** | **10–15%** | 8 (D5.1–D5.8) | ~7 Qs | Foundry IQ Skillsets, Hybrid+Semantic L2, `PRE_FILTER`, Document Intelligence vs Content Understanding |
| **Total** | **100%** | **64 / 64** | **~50 Qs** | **D1 + D2 = 55–65% of the entire exam!** |

---

## 2. 12 High-Yield Architecture & Service-Selection Decision Rules

1. **Deployment Tiers (D1):** Pick **Provisioned Throughput Units (PTU)** ONLY for predictable, steady high utilization (`>= 70–80%`) with strict p99 latency SLAs (pair with **Standard Spillover** for bursts). Pick **Global Standard** for best pay-per-use throughput, **Data Zone Standard** for EU/US processing residency, and **Regional Standard** for single-region residency.
2. **Authentication & Networking (D1):** Always pick **`DefaultAzureCredential`** (Managed Identity / Entra ID RBAC) + **`disableLocalAuth=True`** + **Private Endpoints** whenever a prompt says *"least privilege"*, *"keyless"*, *"no secrets in config"*, or *"enterprise security"*.
3. **Prompt Shields — User vs Document / Visual XPIA (D1 & D3):** Enable **User Prompt** detection for direct jailbreaks AND **Document** detection for indirect prompt injection (XPIA) inside retrieved RAG chunks, PDFs, or OCR-extracted image text.
4. **Model Routing & Resilience (D1 & D2):** Use **Foundry Model Router** (or a fast classifier -> SLM/LLM router) when cost optimization across simple and complex queries is requested. Always handle HTTP `429` with exponential backoff + jitter and honor `Retry-After`.
5. **Foundry SDK v2 & Strict JSON (D2):** Use `AIProjectClient(endpoint, credential).get_openai_client()` with the **Responses API** (`responses.create` / `responses.parse(text_format=PydanticModel)`) for guaranteed schema compliance — never rely on raw prompt instructions alone.
6. **Agent Architecture Selection (D2):**
   - **Prompt Agent:** Declarative Foundry Agent Service agent with instructions, tools, and versioning.
   - **Hosted Agent:** Custom containerized agent runtime hosted inside Foundry.
   - **Foundry Workflows:** Visual/declarative multi-step control flows.
   - **Microsoft Agent Framework:** Code-first Python graph orchestration (Sequential, Concurrent, Handoff, Group Chat, Magentic).
7. **MCP vs A2A Protocol (D2):**
   - **MCP (Model Context Protocol):** **Agent-to-Tool** dynamic discovery & execution (Foundry Toolboxes, `language-mcp`, `speech-mcp`, custom Python MCP servers).
   - **A2A (Agent2Agent):** **Agent-to-Agent** discovery and delegation across service or organizational boundaries via `/.well-known/agent-card.json` + Entra ID.
8. **Image Editing, Video & Visual Understanding (D3):**
   - **`gpt-image-1.5` Inpainting:** Transparent PNG mask where **`alpha = 0`** marks the editable region and `alpha = 255` stays locked.
   - **Sora:** Asynchronous text-to-video / image-to-video generation & remix jobs.
   - **Content Understanding Image/Video:** Always use **`generate`** or **`classify`** field methods (NEVER `extract` on image/video analyzers!); use Pro/Agentic Mode for multi-step cross-file reasoning.
   - **Visual XPIA Defense:** Run **Content Safety Image API** + OCR text extraction -> **Prompt Shields Document Attack** scan before sending uploaded images to an LLM.
9. **Deterministic NLP & Translation vs LLM (D4):**
   - Run **Azure AI Language (`TextAnalyticsClient.recognize_pii_entities`)** **BEFORE** an LLM prompt for deterministic PII redaction, NER, opinion mining, and extractive/abstractive summaries (or expose via `language-mcp`).
   - Pick **Azure Translator** when custom **glossaries**, **Document Translation** preserving file layout, or low-cost/low-latency high-volume translation is required; pick LLM translation only for nuanced tone/idiom rewrites.
10. **Speech Modes & Full-Duplex Voice Live API (D4):**
    - **Voice Live API (WebSocket):** Full-duplex sub-second spoken agents with **`azure_semantic_vad`** and barge-in interruption via **`response.cancel`**.
    - **Direct Audio (`gpt-audio-mini`):** Multimodal reasoning directly on raw audio (vocal urgency, background equipment noise).
    - **Speech-to-Text Modes:** **Real-Time** (streaming mic), **Fast Transcription** (`<= 2 hours`, synchronous speed), **Batch** (large async Azure Blob archives), **Custom Speech** (noisy industrial acoustics & domain jargon), **Live Interpreter v2** (open-range language ID + voice-preserving speech translation).
    - **Speech Synthesis:** Neural voice output with **SSML** prosody/phoneme controls or Hosted **Speech MCP**.
11. **Foundry IQ Indexing, Skillsets & Search Grounding (D5):**
    - **Skillset Pipeline:** `OcrSkill` -> `MergeSkill` -> `SplitSkill` -> `AzureOpenAIEmbeddingSkill` -> `WebApiSkill` (with **`authResourceId`** for keyless Entra ID) -> **`indexProjections`** (parent-child chunks MUST use **`keyword`** analyzer on `chunk_id`!).
    - **Retrieval Ranking:** **Hybrid (BM25 + HNSW Vector via RRF) + Semantic Ranker L2** (`AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID`) beats pure BM25 or pure vector for enterprise RAG.
    - **Security/Safety Filtering:** Always choose **`VectorFilterMode.PRE_FILTER`** (filters before kNN search) — NEVER `POST_FILTER` for strict compliance or security-trimmed queries.
12. **Document Intelligence vs Azure Content Understanding (D5):**
    - **Document Intelligence (`DocumentIntelligenceClient`):** Best for classic OCR (`prebuilt-read`), structured tables/key-values/Markdown (`prebuilt-layout`, `DocumentContentFormat.MARKDOWN`), standard invoices/receipts (`prebuilt-invoice`), and Custom Template / Neural / Composed models with confidence-based human escalation.
    - **Azure Content Understanding (`ContentUnderstandingClient`):** Best for multimodal documents containing **embedded charts, diagrams, and photos** that need semantic Markdown descriptions (`prebuilt-documentSearch` or custom analyzers) with **`estimateFieldSourceAndConfidence=True`** to return `D(page, polygon)` source grounding spans.

---

## 3. 10 Classic Exam AI-103 Distractor Traps (Eliminate on Sight)

| Trap # | Domain | Exam Distractor Trap | Why It Fails | Winning Answer |
|---|---|---|---|---|
| **1** | D1 | Picking **PTU** for a bursty dev/test workload (or **Global Standard** for a strict p99 latency SLA at 85% steady load) | PTU wastes hourly cost when idle; PAYG lacks latency SLA | PTU for `>=70–80%` steady + SLA; Standard for bursty |
| **2** | D1 | Picking **`AzureKeyCredential`** or User-Only Prompt Shields | Violates keyless least-privilege & misses indirect PDF/RAG attacks | `DefaultAzureCredential` + `disableLocalAuth=True` + Document Shield |
| **3** | D2 | Swapping **MCP** and **A2A** | MCP is for tools; A2A is for cross-boundary agents | MCP = Agent-to-Tool; A2A = Agent-to-Agent (`agent-card.json`) |
| **4** | D2 | Relying on `"Return valid JSON"` in a system prompt without schema enforcement | Probabilistic formatting can still break downstream parsers | `responses.parse` with strict Pydantic `text_format` + CI/CD Eval Gate |
| **5** | D3 | Editing a photo region with full text-to-image regen or Sora | Alters unchanged pixels or targets video instead of image inpainting | `gpt-image-1.5` mask edit (`alpha=0` editable region) |
| **6** | D3 | Using `GenerationMethod.EXTRACT` on a Content Understanding image/video analyzer | Image/video analyzers reject `extract` (documents only) | Use `generate` or `classify` on CU image/video + OCR Prompt Shield |
| **7** | D4 | Sending unredacted customer PII into an LLM prompt to "ask the model to mask it" | Leaks raw PII to model endpoints and telemetry traces | Run `TextAnalyticsClient.recognize_pii_entities` **before** the LLM |
| **8** | D4 | Picking **Batch STT** (Blob) or slow cascaded voice for an interactive barge-in voice agent | Batch is async; cascaded adds latency and breaks barge-in | **Voice Live API** (`azure_semantic_vad` + `response.cancel`) |
| **9** | D5 | Picking **`VectorFilterMode.POST_FILTER`** for security/LOTO filtering or `standard` analyzer on `chunk_id` | `POST_FILTER` drops hits after kNN; `standard` tokenizes chunk keys | **`VectorFilterMode.PRE_FILTER`** + **`keyword`** analyzer on `chunk_id` |
| **10** | D5 | Picking **Document Intelligence `prebuilt-read`** to describe embedded charts/photos, or forgetting CU grounding flag | `prebuilt-read` extracts raw text only; CU omits spans unless enabled | **Content Understanding** + `estimateFieldSourceAndConfidence=True` |

---

## 4. Python SDK & Enum Quick-Reference Table

| Task | Package | Exact Class / Enum / Parameter |
|---|---|---|
| Foundry v2 Project & Strict JSON | `azure-ai-projects` | `AIProjectClient(endpoint, DefaultAzureCredential()).get_openai_client().responses.parse(...)` |
| Foundry Agent + Search Grounding | `azure-ai-projects` | `AzureAISearchTool` + `AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID` |
| Keyless Entra ID Auth | `azure-identity` | `DefaultAzureCredential()` + resource `disableLocalAuth=True` |
| Search Pre-Filtering | `azure-search-documents` | `SearchClient` + `VectorFilterMode.PRE_FILTER` |
| Document Layout Markdown | `azure-ai-documentintelligence` | `DocumentIntelligenceClient` + `DocumentContentFormat.MARKDOWN` |
| Multimodal Grounded Extraction | `azure-ai-contentunderstanding` | `ContentUnderstandingClient` + `GenerationMethod.{EXTRACT,CLASSIFY,GENERATE}` + `estimateFieldSourceAndConfidence=True` |
| Pre-LLM PII & Deterministic NLP | `azure-ai-textanalytics` | `TextAnalyticsClient.recognize_pii_entities(...)` |
| Text/Image Safety & Shields | `azure-ai-contentsafety` | `ContentSafetyClient.analyze_image(...)` + Prompt Shields (`userPrompt` + `documents`) |
| Full-Duplex Voice Agent | Voice Live API (WebSocket) | `turn_detection.type="azure_semantic_vad"`, barge-in `response.cancel` |
| GenAI Tracing & CI/CD Gates | `azure-monitor-opentelemetry` | `gen_ai.*` spans + GitHub Actions OIDC `microsoft/ai-agent-evals` |

---

## 5. Complete 64 / 64 Official Objectives Coverage Map

- **Domain 1 (16/16 — 25–30%):** D1.1 Models (L1.3, L3.1, L8.6) · D1.2 Services (L1.3, L8.6) · D1.3 Retrieval/Indexing (L1.3, L3.3, L8.1–8.2) · D1.4 Memory/Tools (L1.3, L4.1–4.4) · D1.5 Infrastructure (L1.1, L1.4, L2.3) · D1.6 Deployment Options (L1.5, L8.6) · D1.7 Configure Deployments (L1.5, L4.1) · D1.8 CI/CD Pipelines (L5.5) · D1.9 Quotas/Rate Limits/Cost (L1.1, L2.1) · D1.10 Monitor Performance/Drift/Safety (L2.2, L5.4) · D1.11 Monitor Ingestion/Index Health (L2.2, L8.1–8.2) · D1.12 Security/Managed Identity/Keyless/Private Net (L2.3) · D1.13 Safety Filters/Guardrails/Prompt Shields (L2.4, L6.5) · D1.14 Responsible AI Evaluators (L2.4, L3.5, L5.4) · D1.15 Trace Auditing & Approvals (L2.5, L4.5, L5.4) · D1.16 Agent Governance & Tool Controls (L2.5, L4.5).
- **Domain 2 (16/16 — 30–35%):** D2.1 Consume Models (L1.5, L3.1) · D2.2 RAG in Apps (L3.3, L8.2) · D2.3 Tool-Augmented & Multistep Flows (L3.4, L5.1) · D2.4 Evaluate Apps & Fabrications (L3.5, L5.4–5.5) · D2.5 Foundry SDK Connectors (L3.1–3.2, L3.4) · D2.6 Connect to Foundry Project (L3.1) · D2.7 Agent Roles & Tool Schemas (L4.1) · D2.8 Retrieval/Function/Memory Agents (L4.2) · D2.9 Agent Tools/MCP/OpenAPI/IQ (L4.3–4.4) · D2.10 Orchestrated Multi-Agent & A2A (L5.1–5.2) · D2.11 Safeguards & HITL Approvals (L4.5, L5.1) · D2.12 Agent Monitoring & Error Analysis (L5.4) · D2.13 Tune Prompts & Parameters (L3.2) · D2.14 Model Reflection & Self-Critique (L5.3) · D2.15 OpenTelemetry Observability (L5.4) · D2.16 Multi-Model & Hybrid LLM+Rules (L5.3).
- **Domain 3 (16/16 — 10–15%):** D3.1 Image Generation (L6.1) · D3.2 Video Generation/Sora (L6.2) · D3.3 Mask Inpainting (L6.1) · D3.4 Video Editing/Remix (L6.2) · D3.5 Generation Controls (L6.1–6.2) · D3.6 Multimodal Context (L6.3) · D3.7 Captions (L6.3) · D3.8 Grounded Visual Q&A (L6.3) · D3.9 Accessibility Alt-Text (L6.3) · D3.10 CU Visual Characteristics (L6.4) · D3.11 CU Video Segments (L6.4) · D3.12 Single-Task & Pro/Agentic Mode (L6.4) · D3.13 Objects/Components/Regions (L6.3–6.4) · D3.14 Unsafe Visual Filters (L6.5) · D3.15 Visual Prompt Injection XPIA (L6.5) · D3.16 Visual Policy & Watermarks (L6.5).
- **Domain 4 (8/8 — 10–15%):** D4.1 Entities/Topics/Summaries/JSON & Language MCP (L7.1) · D4.2 Sentiment/Tone/Safety/PII (L7.1–7.2) · D4.3 Azure Translator vs LLM Flows (L7.2) · D4.4 Domain Compliance Customization (L7.2) · D4.5 Speech-to-Text, Speech Synthesis & Speech MCP (L7.3) · D4.6 Voice Live API & Custom Speech (L7.4) · D4.7 Direct Audio Multimodal Reasoning (L7.4) · D4.8 Speech Translation & Live Interpreter (L7.5).
- **Domain 5 (8/8 — 10–15%):** D5.1 Multimodal Ingestion & Indexing (L8.1) · D5.2 Semantic/Hybrid/Vector Grounding (L8.2) · D5.3 Built-in & Custom WebApi Skills (L8.1) · D5.4 RAG Ingestion & OCR (L8.1–8.2) · D5.5 Connect Retrieval to Agents/Workflows (L8.2) · D5.6 Document Intelligence OCR/Layout/Fields (L8.3) · D5.7 Grounded CU Representations (L8.4) · D5.8 CU Markdown & Structured Analyzers (L8.4).

---

## 6. 7-Day Final Review Checklist, Open-Book Learn Strategy & Annual Renewal

### 7-Day Countdown
- **Days 1–2:** Focus 100% on **Domain 1 (25–30%) + Domain 2 (30–35%)** — together `55–65%` of the exam! Drill keyless Entra ID, PTU vs Standard, Prompt Shields, `responses.parse`, MCP vs A2A, Agent Framework topologies, OTel, and GitHub Actions eval gates.
- **Day 3:** **Domain 3 (10–15%)** — `gpt-image-1.5` `alpha=0` masks, Sora async jobs, multimodal alt-text/Q&A, CU image/video (`generate`/`classify`), and Content Safety + OCR Visual XPIA.
- **Day 4:** **Domain 4 (10–15%)** — Pre-LLM Language PII, `language-mcp`, Translator glossaries/Document Translation, STT modes (`Real-Time` / `Fast <=2h` / `Batch`), SSML speech synthesis, Voice Live API (`azure_semantic_vad`, `response.cancel`), `gpt-audio-mini`, Custom Speech, Live Interpreter v2.
- **Day 5:** **Domain 5 (10–15%)** — Foundry IQ Skillsets (`OcrSkill`/`MergeSkill`/`SplitSkill`/`WebApiSkill` `authResourceId`/`indexProjections` `keyword` `chunk_id`), `VectorFilterMode.PRE_FILTER`, `VECTOR_SEMANTIC_HYBRID`, Document Intelligence vs Content Understanding (`estimateFieldSourceAndConfidence=True`).
- **Day 6:** Complete **Section 9's Three Full-Length 50-Question Exam Simulations** under real `90 sec/question` pacing and review every missed rationale.
- **Day 7:** Light 30-minute skim of this Cheat Sheet + Decision Matrix, verify Pearson VUE system check, and rest before exam day.

### Microsoft Learn Open-Book Sandbox Rules (Pearson VUE)
- **Passing Score:** `700 / 1000` (scaled score, no penalty for guessing — never leave a question blank!).
- **Pacing:** `100 minutes` for ~45–60 questions including 1–2 Case Studies. Aim for **`~90 seconds per question`**, leaving a **15-minute buffer** for Case Studies and flagged items. Note: Case Study blocks lock once you submit them, so finalize each Case Study carefully before advancing.
- **When to Open Microsoft Learn:** Use the split-pane Microsoft Learn browser **ONLY** to confirm an exact Python SDK class name, enum member (e.g., `VectorFilterMode.PRE_FILTER`, `AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID`), REST parameter, or RBAC role name in under 45 seconds. **NEVER** try to learn a core architecture concept from scratch during the exam — that is the #1 time-burn trap!
- **Free Annual Renewal:** Your Associate certification is valid for 1 year and renews **free of charge** online on Microsoft Learn (unproctored, open-book, unlimited retakes within the 6-month renewal window prior to expiration).

---

**Next Up -> Section 9:** Put every rule into practice across **Three Full-Length 50-Question Exam AI-103 Live Walkthrough Simulations** (150 original, exam-calibrated questions with live distractor dissection and open-book Learn timing)!
