# Lesson 8.4 — Grounded Document Analyzers & Markdown/JSON Outputs with Azure Content Understanding

Hands-on reference materials for **Microsoft Exam AI-103: Developing AI Apps and Agents on Azure** (Objectives **D5.7** and **D5.8**).

## Included Files

- `meridian_cu_document_rag.py` — End-to-end 4-stage keyless Python pipeline generating a two-page multimodal PDF (`meridian_pump_p14_inspection_report.pdf` with dense telemetry tables, embedded gauge photo, and four-hour pressure-trend chart), benchmarking `DocumentIntelligenceClient` (`prebuilt-layout` Markdown) head to head against `ContentUnderstandingClient` (`prebuilt-documentSearch`), deploying custom GA analyzer `meridian_inspection_doc_analyzer` (`extract` + `classify` + `generate` with `estimate_field_source_and_confidence=True`), and grounding a live `gpt-4.1-mini` Foundry Agent with read-only Foundry IQ SOP lookup and programmatic `D(page, polygon)` citation verification.
- `meridian_cu_doc_audit.py` — Live governance and verification audit confirming `disableLocalAuth=true` via Azure CLI, inspecting the live Microsoft Foundry Content Understanding registry (`92` live analyzers: `88` Microsoft prebuilt + `4` custom), validating `100%` `D(page, polygon)` source grounding coverage across all `7/7` extract fields (`0.9523` mean confidence), and printing the Exam AI-103 D5.7–D5.8 Decision Matrix.
- `.env.example` — Keyless Microsoft Entra ID environment template (`FOUNDRY_RESOURCE_NAME`, `AZURE_RESOURCE_GROUP`, `FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_COGNITIVE_ENDPOINT`, `FOUNDRY_MODEL_DEPLOYMENT_NAME`, `FOUNDRY_MINI_DEPLOYMENT`, `FOUNDRY_EMBEDDING_DEPLOYMENT`, `AZURE_SEARCH_ENDPOINT`). Zero API keys required.
- `assets/dashboard.html` — 4-card visual summary dashboard generated from live run outputs.
- `assets/cu_doc_rag_manifest.json` & `assets/cu_doc_audit.json` — Recorded sample run outputs from the lesson demonstration.
- `assets/grounded_report.md` — Grounded RAG-ready Markdown output emitted by `meridian_inspection_doc_analyzer` (including semantic gauge and chart descriptions).
- `assets/meridian_pump_p14_inspection_report.pdf` & `assets/pump_p14_pressure_trend_chart.png` — Synthetic two-page multimodal inspection report and embedded pressure-trend chart.
- `notes.md` — Exam AI-103 D5.7 & D5.8 study guide, service decision matrix, schema patterns, and key terms.

## Quickstart (Keyless Entra ID)

1. Install Python dependencies in your virtual environment:

   ```bash
   uv pip install "azure-ai-contentunderstanding==1.1.0" "azure-ai-documentintelligence==1.0.2" azure-ai-projects azure-search-documents openai azure-identity python-dotenv pydantic reportlab Pillow
   ```

2. Sign in with Azure CLI and configure `.env` from `.env.example`:

   ```bash
   az login
   cp .env.example .env
   ```

   Ensure your Microsoft Entra ID identity holds:
   - **Cognitive Services User** on the Microsoft Foundry `AIServices` resource
   - **Cognitive Services OpenAI User** on the Microsoft Foundry `AIServices` resource
   - **Search Index Data Reader** on the Azure AI Search service (for read-only Foundry IQ SOP lookup)

3. Run the 4-stage grounded document analyzer pipeline and live governance audit:

   ```bash
   uv run python meridian_cu_document_rag.py
   uv run python meridian_cu_doc_audit.py
   ```

## Security & Cost Hygiene

- **Zero API keys in code or config:** All Content Understanding, Document Intelligence, Foundry Agent, and Azure AI Search calls authenticate exclusively with `DefaultAzureCredential` (`disableLocalAuth=true`).
- **$0.00/day idle cost:** Uses pay-as-you-go Microsoft Foundry `AIServices` `S0` and existing Azure AI Search Free tier (read-only) with zero paid idle compute provisioned.
- **100% synthetic test corpus:** All inspection reports, telemetry readings, charts, and manifests are synthetic Meridian FieldOps AI artifacts.
