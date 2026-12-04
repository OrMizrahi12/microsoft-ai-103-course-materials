# Lesson 8.5 — Flagship Capstone: End-to-End Multi-Modal, Multi-Agent Platform on Microsoft Foundry

Hands-on flagship capstone reference materials for **Microsoft Exam AI-103: Developing AI Apps and Agents on Azure**, uniting **all five official Exam AI-103 domains** into one runnable, keyless production-grade system.

## Included Files

- `meridian_fieldops_capstone.py` — Complete end-to-end 5-domain keyless Python incident platform on Microsoft Foundry (`DefaultAzureCredential`, zero API keys, `$0.00/day` idle):
  - **Domain 1 (Plan & Manage — 25–30%):** Pre-inference firewall running Azure AI Language PII redaction (`recognize_pii_entities`), Azure AI Content Safety (Text + Image, `0` harm), and Prompt Shields (`0` user/document attacks) before any prompt reaches an LLM.
  - **Domain 3 (Computer Vision & Multimodal — 10–15%):** Structured visual pressure-gauge inspection on `gpt-4.1-mini` (`responses.parse` -> `VisionGaugeReading`), reading `138 PSI` in the red danger zone (`RedZone=True`, `PUMP-P14`).
  - **Domain 4 (NLP & Audio Modality — 10–15%):** Direct raw WAV field-radio intake (`urgent_cavitation_alert.wav`) analyzed via keyless `gpt-audio-mini` (`input_audio` -> `AudioAnomalyReport`), detecting `URGENT` vocal urgency, `CRITICAL` risk, and high-frequency mechanical bearing whine / cavitation.
  - **Domain 5 (Information Extraction & Foundry IQ RAG — 10–15%):** Live Azure Content Understanding custom analyzer (`meridian_inspection_doc_analyzer`) extracting `7/7` `D(page, polygon)` source-grounded PDF fields (`mean conf=0.952`) plus read-only Foundry IQ Hybrid + Semantic Ranker L2 retrieval (`idx-meridian-multimodal-iq`, `VectorFilterMode.PRE_FILTER`, `meridian-semantic-config`) returning `3` critical LOTO SOP hits (`L2=3.034`).
  - **Domain 2 (Generative AI, Multi-Agent Orchestration, HITL, OTel & Eval Gate — 30–35%):** 3-agent sequential + reflection pipeline (`MultimodalIntakeSpecialist` -> `FoundryIQDispatchAgent` -> `SafetyGovernanceCritic`) gated behind an immutable SHA-256 Human-in-the-Loop approval (`ShiftSupervisor-OPS1`), instrumented with `opentelemetry-sdk` (`12` nested W3C spans), and verified by a 6-check automated release evaluation gate (`EVAL GATE: PASS`).
- `meridian_capstone_audit.py` — Independent live governance, OpenTelemetry, and 5-domain audit harness verifying `disableLocalAuth=True`, `0` paid PTUs, Free-tier Azure AI Search (`$0/mo`), ready Content Understanding analyzer, `12`-span W3C trace continuity, zero synthetic PII leakage in output artifacts, and all 5 Exam AI-103 domain invariants (`CAPSTONE AUDIT: PASS`).
- `.env.example` — Keyless Entra ID environment template (`FOUNDRY_RESOURCE_NAME`, `FOUNDRY_PROJECT_NAME`, `AZURE_RESOURCE_GROUP`, `FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_COGNITIVE_ENDPOINT`, `FOUNDRY_MODEL_DEPLOYMENT_NAME`, `FOUNDRY_MINI_DEPLOYMENT`, `FOUNDRY_AUDIO_DEPLOYMENT`, `FOUNDRY_EMBEDDING_DEPLOYMENT`, `AZURE_SEARCH_ENDPOINT`). Zero API keys required.
- `assets/dashboard.html` — Four-card Meridian FieldOps AI Command Center dashboard built directly from live capstone outputs.
- `assets/capstone_manifest.json`, `assets/capstone_otel_trace.json`, `assets/capstone_audit.json` — Recorded sample run outputs from the live capstone execution and audit.
- `assets/pump_p14_gauge.png`, `assets/urgent_cavitation_alert.wav`, `assets/meridian_pump_p14_inspection_report.pdf` — Synthetic Pump P-14 field operations inputs.
- `notes.md` — Full 5-domain Exam AI-103 synthesis study guide, architecture reference, live benchmarks, and five capstone principles.

## Quickstart (Keyless Entra ID)

1. Install dependencies in your Python virtual environment:

   ```bash
   uv pip install "azure-ai-projects>=2.0.0" "azure-ai-contentsafety>=1.0.0" "azure-ai-contentunderstanding>=1.1.0" "azure-ai-textanalytics>=5.4.0" "azure-search-documents>=12.1.0" "azure-identity>=1.27.1" "openai>=3.62.2" "opentelemetry-sdk>=1.45.3" "pydantic>=2.14.4" python-dotenv
   ```

2. Sign in with Azure CLI and configure `.env` from `.env.example`:

   ```bash
   az login
   cp .env.example .env
   ```

   Ensure your Entra ID principal holds least-privilege RBAC roles (`Cognitive Services User`, `Cognitive Services OpenAI User`, `Azure AI User`, and `Search Index Data Reader`) on your Microsoft Foundry and Azure AI Search resources.

3. Run the end-to-end 5-domain capstone pipeline and the live governance audit:

   ```bash
   python meridian_fieldops_capstone.py
   python meridian_capstone_audit.py
   ```

4. Open `assets/dashboard.html` in your browser to inspect the four-card Command Center view.

## Security & Cost Hygiene

- **Zero API keys anywhere:** All SDK clients authenticate exclusively through `DefaultAzureCredential` with `disableLocalAuth=true` enforced on Microsoft Foundry (`AIServices S0`).
- **$0.00/day idle cost:** Uses pay-per-use model deployments (`0` paid PTUs) and Azure AI Search Free SKU (`Semantic Free`, `$0/mo`, read-only query against existing index slots).
- **100% synthetic test artifacts:** All field dispatch notes, gauge imagery, radio audio, and PDF inspection reports are synthetic Meridian Pump P-14 training fixtures.
