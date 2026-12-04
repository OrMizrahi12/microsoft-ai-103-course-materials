# Lesson 8.3 — Multimodal Document Extraction: Azure AI Document Intelligence (Exam AI-103 D5.6)

This folder contains the complete keyless Python codebase, generated sample PDFs, extracted Markdown and JSON outputs, visual dashboard, and study notes from **Lesson 8.3** of the **Microsoft Exam AI-103: Developing AI Apps and Agents on Azure** course.

## Exam Objective Covered
- **D5.6 — Extract information using multimodal pipelines combining OCR, layout analysis, and field extraction**
  - Select cleanly among `prebuilt-read`, `prebuilt-layout`, `prebuilt-invoice`, `prebuilt-receipt`, **Custom Template**, **Custom Neural**, and **Composed** models (up to 100 models behind one ID).
  - Extract tables, key-value pairs (`DocumentAnalysisFeature.KEY_VALUE_PAIRS`), checkbox selection marks (`selected` / `unselected`), bounding polygons (`bounding_regions`), per-field confidence scores, and RAG-ready Markdown (`DocumentContentFormat.MARKDOWN`) using `azure-ai-documentintelligence==1.0.2` and keyless `DefaultAzureCredential`.
  - Enforce deterministic **3-tier confidence-threshold routing** (`>= 0.90` `AUTO_APPROVE`, `0.75–0.89` `LLM_CROSSCHECK` via live `gpt-4.1-mini` structured Pydantic `CrossCheckBatch` against `prebuilt-layout` Markdown, `< 0.75` `HITL_REVIEW` queue) plus automated LOTO safety restart holds when an unselected checkbox is detected.

## Files Included
- `meridian_docintel_extractor.py` — End-to-end 4-stage keyless Document Intelligence pipeline (generates the Meridian Pump P-14 work order and invoice PDFs, runs `prebuilt-read`, `prebuilt-layout` Markdown + `KEY_VALUE_PAIRS`, `prebuilt-invoice`, live `gpt-4.1-mini` cross-checking, and writes `docintel_manifest.json` + `workorder_layout.md`).
- `meridian_docintel_audit.py` — Keyless Exam AI-103 D5.6 audit verifying `disableLocalAuth=true`, querying `DocumentIntelligenceAdministrationClient` (`get_resource_details()` and `list_models()`), benchmarking all 3 prebuilt models live, asserting confidence boundaries + LOTO hold parity, and printing the 5-row D5.6 decision matrix.
- `.env.example` — Keyless environment template (zero API keys).
- `notes.md` — Concise Exam AI-103 Objective D5.6 study sheet, SDK patterns, and model selection decision matrix.
- `assets/dashboard.html` — Self-contained 4-card visual dashboard summarizing the live pipeline and audit metrics.
- `assets/docintel_manifest.json` — Recorded live output manifest from `meridian_docintel_extractor.py`.
- `assets/docintel_audit.json` — Recorded live output from `meridian_docintel_audit.py`.
- `assets/workorder_layout.md` — RAG-ready Markdown extracted live by `prebuilt-layout` (`DocumentContentFormat.MARKDOWN`).
- `assets/meridian_pump_p14_workorder.pdf` — Sample industrial maintenance work order PDF with 5x5 telemetry table and 4 LOTO safety checkboxes.
- `assets/meridian_pump_p14_invoice.pdf` — Sample vendor maintenance invoice PDF with 12 header fields and 3 line items.

## Quick Start
1. Copy `.env.example` to `.env` and populate your Microsoft Foundry custom subdomain endpoint, Foundry project endpoint, and `gpt-4.1-mini` deployment name.
2. Sign in with Azure CLI (`az login`) using an identity granted **Cognitive Services User** and **Cognitive Services OpenAI User** on your Microsoft Foundry `AIServices` resource.
3. Install dependencies:
   ```bash
   uv pip install azure-ai-documentintelligence==1.0.2 azure-ai-projects azure-identity openai pydantic reportlab pillow python-dotenv
   ```
4. Run the 4-stage extraction pipeline and live model audit:
   ```bash
   uv run python meridian_docintel_extractor.py
   uv run python meridian_docintel_audit.py
   ```
5. Open `assets/dashboard.html` in a browser to inspect the 4-card Document Intelligence summary dashboard.
