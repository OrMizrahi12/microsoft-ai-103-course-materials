# Lesson 7.2 — Multilingual Translation (Azure Translator & LLM Flows) & Domain Customization

Hands-on reference materials for **Microsoft Exam AI-103: Developing AI Apps and Agents on Azure** (Objectives **D4.2**, **D4.3**, and **D4.4**).

## Included Files

- `meridian_multilingual_compliance.py` — End-to-end 4-stage keyless Python pipeline uniting **Azure Translator** (`azure-ai-translation-text==2.0.0`) with inline **Dynamic Dictionary** (`mstrans:dictionary`) glossary locking, **Azure AI Language** targeted multilingual PII redaction (`categories_filter=["Person", "PhoneNumber", "Email", "Address"]`), native sentiment & English opinion mining, **Azure AI Content Safety Text API** (`EightSeverityLevels`, `0..7`), and **few-shot `gpt-4.1-mini`** compliance extraction with a strict Pydantic `MeridianComplianceSummary` schema.
- `meridian_translation_audit.py` — Live verification harness proving `disableLocalAuth=true` keyless posture, head-to-head Dynamic Dictionary glossary override (`Plain NMT 2/4` vs `Dynamic Dictionary 4/4`), pre-LLM multilingual PII zero-leak verification (`0/9` leaked across `de`, `es`, `ja`), and zero-shot (`2/4`, non-JSON) vs few-shot (`4/4`, strict Pydantic JSON) customization.
- `.env.example` — Keyless Entra ID environment template (`FOUNDRY_RESOURCE_NAME`, `FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_RESOURCE_ID`, `AZURE_REGION=eastus2`, `FOUNDRY_MINI_DEPLOYMENT=gpt-4.1-mini`). Zero API keys required.
- `assets/dashboard.html` — 4-card visual summary dashboard generated from live run outputs.
- `assets/multilingual_manifest.json` & `assets/translation_audit.json` — Recorded sample run outputs from the lesson demonstration.
- `notes.md` — Exam AI-103 D4.2–D4.4 study guide, architecture decision matrix, and key terms.

## Quickstart (Keyless Entra ID)

1. Install Python dependencies in your virtual environment:

   ```bash
   uv pip install "azure-ai-translation-text==2.0.0" "azure-ai-textanalytics>=5.4.0" "azure-ai-projects>=2.0.0" "openai>=3.62.2" httpx azure-identity pydantic python-dotenv
   ```

2. Sign in with Azure CLI and configure `.env` from `.env.example`:

   ```bash
   az login
   cp .env.example .env
   ```

   Ensure your Microsoft Entra ID identity holds **Cognitive Services User** (or **Azure AI User**) on your Microsoft Foundry `AIServices` resource (`disableLocalAuth=true`).

3. Run the 4-stage multilingual compliance pipeline and the controlled audit:

   ```bash
   uv run python meridian_multilingual_compliance.py
   uv run python meridian_translation_audit.py
   ```

## Security & Cost Hygiene

- **Zero API keys in code:** All SDK clients (`TextTranslationClient`, `TextAnalyticsClient`, `AIProjectClient`, and Content Safety REST requests) authenticate exclusively via `DefaultAzureCredential` with scope `https://cognitiveservices.azure.com/.default`.
- **$0.00/day idle cost:** Uses pay-as-you-go `AIServices` `S0` with zero dedicated hourly endpoints provisioned.
- **100% synthetic test data:** All incident reports use placeholder personas (`Lukas Weber`, `Sofia Navarro`, `Kenji Sato`), `555-01xx` phone numbers, and RFC 2606 `.example` addresses.
