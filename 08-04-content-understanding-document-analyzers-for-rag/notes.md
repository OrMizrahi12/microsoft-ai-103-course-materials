# Lesson 8.4 Study Notes — Grounded Document Analyzers & Markdown/JSON Outputs with Azure Content Understanding

**Exam Coverage:** Microsoft Exam AI-103 — Domain 5: Objectives **D5.7** & **D5.8**

## 1. Document Intelligence vs. Azure Content Understanding (Objective D5.7)

| Workload / Requirement | Choose on Exam AI-103 | Why It Wins |
|---|---|---|
| High-volume OCR, rigid AP invoices/receipts, custom neural or composed models (up to 100 models) | **Azure AI Document Intelligence** (`prebuilt-read`, `prebuilt-layout`, `prebuilt-invoice`, Custom Neural/Composed) | Fastest raw layout/OCR (`8,982ms` on our 2-page PDF), deterministic key-value/checkbox extraction, and trained custom model spectrum. Stops at figure bounding boxes (`0` semantic descriptions). |
| Multimodal RAG PDFs with embedded photos, gauges, diagrams, or trend charts | **Azure Content Understanding** (`prebuilt-documentSearch`) | Emits clean RAG-ready Markdown AND automatically generates semantic descriptions of embedded photos and charts (`+1,717` extra Markdown characters on our 2-page PDF). |
| Zero-shot schema combining literal extraction, classification, and synthesis with page-polygon provenance | **Azure Content Understanding Custom Document Analyzer** (`base_analyzer_id="prebuilt-document"`) | Unites `extract`, `classify`, and `generate` fields in one schema with `estimateFieldSourceAndConfidence=True` emitting `D(page, polygon)` source coordinates. |
| Cross-modal pipelines spanning documents, images, audio, and video | **Azure Content Understanding** | Single unified API and Microsoft Foundry catalog covering all four modalities under one governed `AIServices` resource. |

## 2. Measured Live Benchmark (Same 2-Page Multimodal PDF)

| Analyzer | Latency | Tables / Figures | Semantic Figure Descriptions | RAG Markdown | Grounding |
|---|---:|---|---:|---:|---|
| Document Intelligence `prebuilt-layout` | `8,982 ms` | 4 tables / 2 figure boxes | **0** | `4,081 chars` | Geometry only |
| Content Understanding `prebuilt-documentSearch` | `16,476 ms` | 4 tables / 2 figures | **2** (gauge photo + trend chart) | `5,798 chars` (`+1,717`) | Semantic Markdown |
| Custom `meridian_inspection_doc_analyzer` | `17,057 ms` | 4 tables / 2 figures + 10 fields | **2** + structured JSON | `4,630 chars` | **7/7 `D(page, polygon)` spans** (`0.9523` mean conf) |

## 3. Custom Document Analyzer Design Rules (Objective D5.8)

1. **Base Analyzer & Regional Models:**
   - Extend `base_analyzer_id="prebuilt-document"` via `ContentUnderstandingClient.begin_create_analyzer(..., allow_replace=True)`.
   - Pin `models={"completion": "gpt-4.1", "embedding": "text-embedding-3-large"}` using regional Standard deployments so GA (`2025-11-01`) analysis runs cleanly in-geography.
2. **Mandatory Grounding Configuration (`ContentAnalyzerConfig`):**
   - `enable_ocr=True`, `enable_layout=True`, `enable_figure_description=True`, `enable_figure_analysis=True`
   - `table_format="markdown"`, `chart_format="markdown"`
   - **`estimate_field_source_and_confidence=True`** — **Exam Trap:** GA Content Understanding rejects any `GenerationMethod.EXTRACT` field if `estimateFieldSourceAndConfidence` is `False`, because literal extraction requires verifiable `D(page, polygon)` source spans and confidence scores.
3. **Three Field Generation Methods (`GenerationMethod`):**
   - **`EXTRACT`** — Literal value extraction anchored to exact `D(page, polygon)` spans (e.g., `report_id`, `asset_id`, `peak_discharge_pressure_psi`, `bearing_temp_c`, `vibration_mm_s`, `loto_breaker_id`, `replacement_seal_kit_sku`, `telemetry_readings`).
   - **`CLASSIFY`** — Constrained enum classification (e.g., `dispatch_severity` across `["CRITICAL", "HIGH", "NORMAL"]`).
   - **`GENERATE`** — Cross-evidence synthesis combining table values, chart trends, gauge photos, and LOTO rules (e.g., `executive_safety_summary`).

## 4. Programmatic Provenance Verification for Foundry Agents

- Feed **grounded Markdown** (`grounded_report.md`), **structured JSON fields with `D(page, polygon)` spans**, and **read-only Foundry IQ SOP context** (`idx-meridian-multimodal-iq`) into `responses.parse(..., text_format=GroundedAgentAnswer)` on `gpt-4.1-mini`.
- Enforce a strict Pydantic contract (`GroundedCitation` requiring `claim`, `page`, and verbatim `source_span`), then **programmatically verify** every returned citation against the real `D(page, polygon)` spans emitted by Content Understanding (`6/6` citations verified verbatim, zero ungrounded hallucinations).

## 5. Keyless Security & Governance

- One Microsoft Foundry `AIServices` `S0` resource (`disableLocalAuth=true`) serves both Document Intelligence (`cognitiveservices.azure.com`) and Content Understanding (`services.ai.azure.com`) over keyless `DefaultAzureCredential`.
- Verify live posture via Azure CLI (`disableLocalAuth=True`), `list_analyzers()` (`92` live analyzers: `88` prebuilt + `4` custom), and Microsoft Foundry's **Document Intelligence and Content Understanding** hub (`API Key authentication is disabled` inside both `Document search` and `Layout` endpoint drawers).

## 6. Five Key Terms to Remember

1. **Document Intelligence vs. Content Understanding:** Fast OCR/layout and custom neural/composed models vs. semantic figure/chart captions and unified multimodal schemas.
2. **`prebuilt-documentSearch`:** Prebuilt Content Understanding analyzer emitting RAG-ready Markdown with automatic image and chart descriptions.
3. **`extract`, `classify`, and `generate` Methods:** Combining literal span extraction, enum classification, and cross-evidence synthesis inside one custom schema.
4. **`estimateFieldSourceAndConfidence`:** Required flag for `extract` fields to emit confidence scores and verifiable `D(page, polygon)` coordinates.
5. **Programmatic Provenance Verification:** Validating every Foundry Agent citation verbatim against real Content Understanding source spans.
