# Lesson 8.6 — Exam AI-103 Mastery: Architecture Decision Matrix, Exam Traps & Scenario Walkthroughs

Hands-on reference materials and printable exam-day study kit for **Microsoft Exam AI-103: Developing AI Apps and Agents on Azure** (**Final Core Lesson 41 / 41** — 100% synthesis across all **5 Domains** and all **64 / 64** official Study Guide objectives ahead of Section 9's three full-length 50-question exam simulations).

## Included Files

- `meridian_exam_mastery_drill.py` — End-to-end 4-stage keyless Python mastery drill (`6.4s` live, `$0.00/day` idle):
  1. **Live SDK & Keyless Azure Verification** — verifies all `9 / 9` official Exam AI-103 Python SDK symbols (`AIProjectClient`, `AzureAISearchTool`, `AzureAISearchQueryType`, `SearchClient`, `VectorFilterMode`, `DocumentIntelligenceClient`, `ContentUnderstandingClient`, `GenerationMethod`, `TextAnalyticsClient`, `ContentSafetyClient`, `DefaultAzureCredential`), acquires a live Microsoft Entra ID token (`EntraToken=True`), and inspects live Azure posture (`disableLocalAuth=True`, `0` paid PTUs, Free Azure AI Search & Free Semantic tier).
  2. **10-Scenario Architecture & Distractor-Trap Elimination Engine** — evaluates `10 / 10` exam scenarios (`D1-S1` through `D5-S2`, two per domain) mapping constraint keywords to winning Azure AI services/SDK symbols while rejecting Microsoft's classic distractors.
  3. **5-Domain Blueprint & Pearson VUE Pacing Math** — maps all `64 / 64` objectives (`D1 25–30%` + `D2 30–35%` = `55–65%`; `D3/D4/D5 10–15%` each) onto a `100`-minute exam budget (`~90s/question` + `25`-minute Case Study / Flag buffer, passing score `>= 700 / 1000`).
  4. **Manifest Export** — writes `assets/exam_mastery_manifest.json` (`MASTERY DRILL VERDICT: PASS`).
- `meridian_exam_readiness_audit.py` — Live 4-section Exam Readiness & 12-Trap Audit (`3.7s` live, `$0.00/day` idle) verifying live keyless Foundry + Free Search posture, `64 / 64` objective coverage, `12 / 12` constraint-to-winner-to-reject traps (`T01`–`T12`), the 7-day countdown plan, `<45s` open-book Microsoft Learn syntax lookup rules, and free annual certification renewal (`EXAM READINESS AUDIT: PASS`).
- `assets/exam_ai103_master_cheat_sheet.md` — Printable Markdown Master Cheat Sheet covering the 5-domain blueprint, 12 high-yield service-selection rules, 10 classic distractor traps, Python SDK & enum quick-reference table, complete `64 / 64` objective map, 7-day plan, open-book Microsoft Learn sandbox rules, and annual renewal policy.
- `assets/exam_ai103_decision_matrix.html` — Full-screen interactive (and `@media print` printable) 4-card **Exam AI-103 Master Decision Matrix** with live one-click domain filters (`All`, `D1 Plan`, `D2 Agents`, `D3 Vision`, `D4 NLP/Voice`, `D5 IQ/Docs`). Open directly in any browser.
- `assets/exam_mastery_manifest.json` & `assets/exam_readiness_audit.json` — Recorded live run artifacts from the lesson demonstration.
- `.env.example` — Keyless Microsoft Entra ID environment template (`AZURE_RESOURCE_GROUP`, `FOUNDRY_ACCOUNT_NAME`, `SEARCH_SERVICE_NAME`, `FOUNDRY_PROJECT_ENDPOINT`). Zero API keys required.
- `notes.md` — Concise Exam AI-103 Mastery study notes, five test-day rules, and official Microsoft Learn links.

## Quickstart (Keyless Entra ID)

1. Install the official Azure AI Python SDKs in your virtual environment:

   ```bash
   uv pip install "azure-ai-projects>=2.11.0" "azure-search-documents>=12.1.0" \
     "azure-ai-documentintelligence>=1.0.2" "azure-ai-contentunderstanding>=1.1.0" \
     "azure-ai-textanalytics>=5.4.0" "azure-ai-contentsafety>=1.0.0" \
     "azure-identity>=1.27.1" python-dotenv
   ```

2. Sign in with Azure CLI and configure `.env` from `.env.example`:

   ```bash
   az login
   cp .env.example .env
   ```

   Ensure your Microsoft Entra ID identity holds **Azure AI User** / **Cognitive Services User** and **Search Service Contributor** / **Search Index Data Reader** roles on your Microsoft Foundry and Azure AI Search resources (`disableLocalAuth=true`).

3. Run the Mastery Drill and the 12-Trap Readiness Audit:

   ```bash
   uv run python meridian_exam_mastery_drill.py
   uv run python meridian_exam_readiness_audit.py
   ```

4. Open the interactive printable Decision Matrix in your browser:

   ```bash
   python -m http.server 8777 --directory assets
   # Then open http://127.0.0.1:8777/exam_ai103_decision_matrix.html (or Print -> Save as PDF)
   ```

## Security & Cost Hygiene

- **Zero API keys in code:** All SDK verification and token acquisition use `DefaultAzureCredential` with `disableLocalAuth=true`.
- **$0.00/day idle cost:** Uses pay-per-use Microsoft Foundry deployments (`0` paid PTUs) and Azure AI Search Free SKU + Free Semantic tier (`$0/mo`).
