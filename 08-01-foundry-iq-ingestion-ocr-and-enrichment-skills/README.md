# Lesson 8.1 — Multimodal Ingestion, OCR & Enrichment Skillsets in Foundry IQ (Azure AI Search)

Hands-on reference materials for **Microsoft Exam AI-103: Developing AI Apps and Agents on Azure** (Objectives **D5.1**, **D5.3**, and **D5.4**).

## Included Files

- `meridian_foundry_iq_ingestion.py` — End-to-end 4-stage keyless Python pipeline uploading a 6-file multimodal corpus (PDF with embedded gauge image, image-only scanned PNG inspection sheet, gauge PNG, engineering diagram PNG, radio transcript JSON, video Markdown log) to Azure Blob Storage, provisioning `idx-meridian-multimodal-iq`, `ss-meridian-multimodal` (`OcrSkill` -> `MergeSkill` -> `SplitSkill` 1000/150 -> `AzureOpenAIEmbeddingSkill` 3,072d + `SearchIndexerIndexProjection`), running `ixr-meridian-multimodal` with `image_action="generateNormalizedImages"`, and enriching all projected chunks via the live Starlette Custom `WebApiSkill`.
- `meridian_custom_skill.py` — Starlette `POST /enrich` Custom `WebApiSkill` implementing the exact Azure AI Search `values` / `recordId` / `data` / `errors` / `warnings` contract, plus `build_web_api_skill_definition()` wiring `batch_size=4`, `degree_of_parallelism=2`, and keyless Entra ID `auth_resource_id`.
- `meridian_ingestion_audit.py` — Live verification harness proving `disableLocalAuth=true` on Microsoft Foundry, Free Search SKU (`$0.00/day` idle) with System-Assigned Managed Identity holding all 3 RBAC roles, live incremental indexer re-run (`itemsProcessed=0` in `4,591ms`), scanned-PNG pixel OCR retrieval (`P14-MS-09` -> `02_scanned_inspection_sheet_p14.png`, `429ch`), and the Exam AI-103 Domain 5 Decision Matrix.
- `.env.example` — Keyless Entra ID environment template (`AZURE_SEARCH_ENDPOINT`, `AZURE_STORAGE_ACCOUNT`, `AZURE_STORAGE_RESOURCE_ID`, `FOUNDRY_RESOURCE_NAME`, `FOUNDRY_RESOURCE_ID`, `FOUNDRY_COGNITIVE_ENDPOINT`, `FOUNDRY_EMBEDDING_DEPLOYMENT`, `AZURE_RESOURCE_GROUP`). Zero API keys required.
- `assets/dashboard.html` — 4-card visual summary dashboard generated from live run outputs.
- `assets/ingestion_manifest.json` & `assets/ingestion_audit.json` — Recorded sample run outputs from the lesson demonstration.
- `assets/corpus/` — Complete 6-file synthetic multimodal Meridian corpus (`834.0 KB` total).
- `notes.md` — Exam AI-103 D5.1 / D5.3 / D5.4 study guide, architecture decision matrix, and key terms.

## Quickstart (Keyless Entra ID)

1. Install Python dependencies in your virtual environment:

   ```bash
   uv pip install "azure-search-documents==12.1.0" azure-storage-blob azure-identity python-dotenv reportlab Pillow starlette uvicorn
   ```

2. Sign in with Azure CLI and configure `.env` from `.env.example`:

   ```bash
   az login
   cp .env.example .env
   ```

   Ensure your Azure AI Search System-Assigned Managed Identity holds:
   - **Storage Blob Data Reader** on the Azure Blob Storage account
   - **Cognitive Services User** on the Microsoft Foundry `AIServices` resource
   - **Cognitive Services OpenAI User** on the Microsoft Foundry `AIServices` resource

3. Run the 4-stage multimodal ingestion pipeline and the live debugging audit:

   ```bash
   uv run python meridian_foundry_iq_ingestion.py
   uv run python meridian_ingestion_audit.py
   ```

## Security & Cost Hygiene

- **Zero API keys or storage keys in code:** Blob Storage uploads use `DefaultAzureCredential`, Search connects to Blob via `ResourceId=...`, and the skillset attaches Microsoft Foundry via `AIServicesAccountIdentity`.
- **$0.00/day idle cost:** Uses Azure AI Search Free tier (`3` indexes max) and pay-as-you-go `AIServices` `S0` (`disableLocalAuth=true`) with zero paid hourly compute provisioned.
- **100% synthetic test corpus:** All PDFs, scanned inspection sheets, diagrams, transcripts, and logs are synthetic Meridian Pump P-14 field operations artifacts.
