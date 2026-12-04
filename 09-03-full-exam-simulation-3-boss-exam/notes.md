# Study Notes — Lesson 9.3: Final Readiness Boss Exam & Open-Book Microsoft Learn Strategy

**Exam:** Microsoft Exam AI-103 — Developing AI Apps and Agents on Azure  
**Scope:** Full 50-question final simulation covering all **64/64 official exam objectives**, featuring the **Cobalt Maritime Energy** Case Study (`Q01–Q05`) and **6 live Open-Book Microsoft Learn Lookup Drills** (`Q08`, `Q18`, `Q26`, `Q34`, `Q42`, `Q48`).

---

## 1. The Four Exam-Day Habits

1. **Anchor on constraint keywords before reading distractors.**
   - Offline / air-gapped / zero egress -> **Foundry Local / ONNX Runtime SLM** (`Q01`, `Q10`).
   - Prevent developers from re-enabling keys -> **Azure Policy (`disableLocalAuth=true`)** + **Managed Identity** + **Key Vault CMK** (`Q02`).
   - Per-tenant TPM caps, chargeback, circuit-breaker failover with zero client changes -> **Azure API Management AI Gateway** (`azure-openai-token-limit`, `azure-openai-emit-token-metric`) (`Q03`).
   - High-volume overnight archive (`24h` SLA, `~50%` discount, isolated quota) -> **Global / Data Zone Batch** (`Q09`).
   - Custom compiled binaries / container runtime inside Foundry -> **Foundry Hosted Agent** (`Q20`).
   - Unpredictable specialist order with shared dynamic task ledger -> **Magentic Hub-and-Spoke orchestration** (`Q24`).
   - Cross-organization remote agent delegation -> **Agent2Agent (A2A)** via `/.well-known/agent-card.json` + `a2a_preview` / `a2a` (`Q25`).
   - 100% deterministic interlocks + variable-complexity NL queries -> **Deterministic rules engine** + **Foundry Model Router** (`Q28`).
   - Sub-50ms vector search at 12M chunks with lower RAM -> **HNSW + Scalar/Binary Quantization + oversampling & rescoring** (`Q46`).
   - Multiple custom document layouts behind ONE single auto-classifying model ID -> **Document Intelligence Composed Model** (`Q49`).
   - Complex PDFs containing embedded charts & photos needing semantic Markdown + custom JSON with source spans -> **Azure Content Understanding** (`Q50`).
2. **Protect your 100-minute Pearson VUE clock (`~90s/question`).**
   - Banking `25` minutes ensures calm, thorough reading of multi-tab Case Studies and flagged questions.
3. **Treat Open-Book Microsoft Learn as a `< 35s` syntax sniper — never a textbook.**
   - **Skip Learn** on conceptual architecture trade-offs.
   - **Open Learn** strictly when multiple choices differ by exact SDK class names, parameter spellings, enum constants, or Bicep/ARM property keys.
4. **Remediate from your Per-Domain Weak-Spot Audit.**
   - **`>= 80%`** in a domain: exam-ready.
   - **`< 75%`** in a domain: spend 30 focused minutes revisiting that course section, prioritizing **D1 (25–30%)** and **D2 (30–35%)** first (`55–65%` combined exam weight).

---

## 2. Six-Drill Open-Book Microsoft Learn Playbook (`< 35s` Each)

| Drill | Domain / Obj | Focused Search Query | Verified Exact Symbol | Common Trap Avoided |
|---|---|---|---|---|
| **Q08** | D1 / D1.7 | `Microsoft.CognitiveServices accounts deployments Bicep versionUpgradeOption raiPolicyName` | `versionUpgradeOption: 'NoAutoUpgrade'` & `raiPolicyName` | Fabricated `autoPatchMode` / `contentFilterId` |
| **Q18** | D2 / D2.13 | `Azure OpenAI Responses API parameters store false max_output_tokens text_format` | `store=False` & `max_output_tokens` | Legacy Chat Completions `max_tokens` |
| **Q26** | D2 / D2.11 | `Microsoft Foundry MCP tool require_approval never always mcp_approval_response` | `require_approval` (`never`/`always` `tool_names`) & `type="mcp_approval_response"` | Fabricated `approval_policy_mode` / `function_call_resume` |
| **Q34** | D3 / D3.10 | `Azure Content Understanding ContentAnalyzerConfig enable_segment GenerationMethod GENERATE EXTRACT video` | `enable_segment=True` & `GenerationMethod.GENERATE` (or `CLASSIFY`) | `GenerationMethod.EXTRACT` fails validation on video/image |
| **Q42** | D4 / D4.7 | `Azure OpenAI gpt-audio-mini input_audio format wav vs Foundry Voice Live API` | `type="input_audio"` with `format="wav"` | Confusing direct acoustic reasoning with Voice Live full-duplex barge-in |
| **Q48** | D5 / D5.6 | `azure-ai-documentintelligence begin_analyze_document prebuilt-layout DocumentContentFormat.MARKDOWN` | `model_id="prebuilt-layout"` & `DocumentContentFormat.MARKDOWN` | `prebuilt-read` omits full table/layout Markdown structure |

---

## 3. High-Yield Cross-Domain Quick Reference

- **Cobalt Maritime Energy Case Study (`Q01–Q05`):**
  - `Q01` (`D1.5`): Onboard quantized SLM (Foundry Local / edge runtime) + regional Norway/EU Foundry sync over Private Endpoints.
  - `Q02` (`D1.12`): Subscription Azure Policy (`disableLocalAuth=true`) + User-Assigned Managed Identity (`Azure AI User`) + Key Vault CMK with purge protection.
  - `Q03` (`D1.9`): Azure APIM AI Gateway (`azure-openai-token-limit`, `azure-openai-emit-token-metric`, circuit-breaker backend pools).
  - `Q04` (`D1.13`): Custom Foundry content filter tuning Violence severity (validated with annotate-only telemetry) while keeping Hate, Self-Harm, and User + Document Prompt Shields active.
  - `Q05` (`D1.15`): Immutable Foundry agent versioning + OpenTelemetry GenAI traces in Application Insights + signed human approvals in WORM Azure Blob Storage.
- **Vision, Multimodal & Speech Distinctions:**
  - Transparent UI icons: `gpt-image-1.5` with `background="transparent"` + `output_format="png"` / `"webp"` (never JPEG).
  - Mask inpainting: RGBA PNG where **alpha = 0 (transparent)** is the editable region and **alpha = 255 (opaque)** is preserved.
  - Visual XPIA defense: chain **Azure AI Content Safety Image API** (pixels + C2PA provenance) + **OCR -> Prompt Shields Document attack detection** (hidden text instructions).
  - Speech synthesis SSML (`Q41`): `<say-as interpret-as="characters">` + `speak_ssml_async()`.
  - One known source language to 5 simultaneous real-time target languages (`Q43`): `SpeechTranslationConfig` + `TranslationRecognizer` with 5 `add_target_language(...)` calls.
  - Batch offline audio (`4,000` files in Blob with diarization & timestamps, `Q40`): **Azure AI Speech Batch Transcription API**.
- **Foundry IQ & Information Extraction (`Q44–Q50`):**
  - Prevent giant unchunked parent pollution & split hyphenated keys (`Q44`): `projectionMode: "skipIndexingParentDocuments"` + `keyword` analyzer on `chunk_id`.
  - Exact part codes + conceptual descriptions + extractive captions/answers (`Q45`): **Hybrid Search (BM25 + Vector RRF) + L2 Semantic Ranker** (`query_caption="extractive"`, `query_answer="extractive"`).
  - Agent grounding (`Q47`): `AzureAISearchTool` with `AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID` and OData `filter`.

---

## 4. Final Pre-Exam Readiness Checklist

- [ ] Score **`>= 80%`** across all 5 domains (`>= 800 / 1000` scaled) on a timed solo pass of `exam_sim_3.html`.
- [ ] Practice opening and closing the Microsoft Learn lookup drawer in **`<= 35 seconds`** on all 6 syntax drills.
- [ ] Review any missed rationale in `exam_sim_3_rationale_guide.md` before exam day.
