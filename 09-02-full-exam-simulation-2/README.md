# Lesson 9.2 — Full Exam AI-103 Simulation #2: Production Multi-Agent, Security, RAG & Edge Cases

Welcome to the student kit for **Full Exam AI-103 Simulation #2**, a complete 50-question, 100-minute timed practice exam calibrated to the official **Microsoft Certified: Azure AI Apps and Agents Developer Associate (`Exam AI-103`)** blueprint (effective April 16, 2026; passing score `>= 700 / 1000`).

---

## Included Files

| File | Purpose |
|---|---|
| `exam_sim_2.html` | Self-contained offline interactive exam simulator (100-minute countdown timer, question navigator, flag-for-review, instant Check Answer rationales, and 5-domain Final Mastery Report) |
| `exam_sim_2_questions.json` | Complete 50-question bank with domain tags, blueprint objectives, constraint chips, correct keys, and distractor rationales |
| `exam_sim_2_rationale_guide.md` | Printable 50-question study & answer rationale guide covering every winning architecture choice and why each distractor fails |

---

## Quick Start (100% Offline)

1. Download or clone this folder to your machine.
2. **Double-click `exam_sim_2.html`** to open the simulator directly in any modern browser (Chrome, Edge, Firefox, or Safari) — no server, build step, or internet connection required.
3. Click **Start Exam Simulation #2** to take all 50 questions under the real 100-minute countdown timer, or use the **Navigator (50)** button to jump to specific domains.
4. After completing the simulation, review your **Final Mastery Report** (`>= 700 / 1000` passing bar) and cross-check any missed objectives in `exam_sim_2_rationale_guide.md`.

---

## Two Enterprise Case Studies

- **Case Study #1 — Helios AeroLogistics (`Q01–Q05`, Domain 1):** Global air-cargo carrier designing EU-resident nightly cargo manifest workloads (`Data Zone Standard EU`, zero idle hourly spend) alongside steady 78% 24/7 Heathrow customs triage (`Data Zone PTU EU` + Spillover), shared `User-Assigned Managed Identity` with `disableLocalAuth=true` and Private DNS, OCR + Prompt Shields Document Attack (XPIA) defense across broker PDFs and ramp crate photos, `Microsoft Foundry Model Router` single-endpoint routing, and APIM `llm-token-limit` + budget alerts.
- **Case Study #2 — Vanguard BioLabs (`Q15–Q19`, Domain 2):** Clinical genomics multi-agent Trial Protocol & Compound Safety platform using **Microsoft Agent Framework** deterministic Python DAGs with parallel fan-out/fan-in and checkpoints, cross-tenant delegation via **Agent2Agent (A2A)** (`/.well-known/agent-card.json`), internal Lab LIMS **MCP Toolbox** with delegated Entra ID OAuth and per-tool human-in-the-loop approval (`MCPToolRequireApproval`), bounded Generator-Critic reflection paired with deterministic Python validators, and `azure-monitor-opentelemetry` + GitHub Actions Entra ID OIDC evaluation gates (`ToolCallAccuracy >= 0.90`).

---

## Official 5-Domain Question Matrix (50 Questions)

| Domain | Official Blueprint Weight | Questions | Question IDs | Format Breakdown |
|---|---:|---:|---|---|
| **D1: Plan & Manage an Azure AI Solution** | 25–30% | **14** (28%) | `Q01–Q14` | 5 Case Study (`Q01–Q05`) · 1 Bicep Code (`Q06`) · 3 Multi-Select (`Q07, Q10, Q14`) · 1 Ordering (`Q13`) · 4 Edge-Case Single |
| **D2: Implement Generative AI & Agent Solutions** | 30–35% | **16** (32%) | `Q15–Q30` | 5 Case Study (`Q15–Q19`) · 4 Python SDK Code (`Q20, Q24, Q26, Q28`) · 2 Multi-Select (`Q25, Q27`) · 1 Ordering (`Q30`) · 4 Edge-Case Single |
| **D3: Implement Computer Vision & Multimodal** | 10–15% | **7** (14%) | `Q31–Q37` | 2 Python Code (`Q31, Q37`) · 1 Multi-Select (`Q33`) · 4 Edge-Case Single |
| **D4: Implement NLP & Speech Solutions** | 10–15% | **6** (12%) | `Q38–Q43` | 1 Voice Live Code (`Q41`) · 2 Multi-Select (`Q38, Q40`) · 3 Edge-Case Single |
| **D5: Implement Information Extraction Solutions** | 10–15% | **7** (14%) | `Q44–Q50` | 3 Python SDK Code (`Q44, Q47, Q50`) · 1 Multi-Select (`Q48`) · 3 Edge-Case Single |
| **Total** | **100%** | **50** | `Q01–Q50` | **10 Case Study · 11 Code · 9 Multi-Select · 2 Ordering · 18 Edge-Case Single** |

---

## Recommended Study Routine

1. **First pass (Timed Exam Mode):** Complete all 50 questions in `exam_sim_2.html` without opening the rationale guide. Target `>= 80%` (`>= 40 / 50`) for comfortable exam-day margin above the `700 / 1000` passing score.
2. **Error log review:** Open `exam_sim_2_rationale_guide.md` for every flagged or missed question and note the exact operational constraint chip that ruled out each distractor.
3. **Retake for mastery:** Click **Retake Simulation** in `exam_sim_2.html` 24–48 hours later and verify you recognize every SDK parameter (`disableLocalAuth`, `PromptAgentDefinition`, `mcp_approval_response`, `azure_semantic_vad`, `PRE_FILTER`, `SKIP_INDEXING_PARENT_DOCUMENTS`) on sight.

---

## Primary Microsoft Learn References

- [Exam AI-103 Study Guide](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-103)
- [Microsoft Foundry Deployment Types & Spillover](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/concepts/models)
- [Microsoft Foundry Agent Service, MCP & A2A](https://learn.microsoft.com/en-us/azure/ai-foundry/agents/overview)
- [Azure AI Content Safety & Prompt Shields](https://learn.microsoft.com/en-us/azure/ai-services/content-safety/concepts/jailbreak-detection)
- [Azure AI Search Vector Filtering & Index Projections](https://learn.microsoft.com/en-us/azure/search/vector-search-filters)
- [Azure Content Understanding & Document Intelligence](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/overview)
