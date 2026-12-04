# Lesson 9.1 — Full Exam AI-103 Simulation #1: Core Architecture, Agents & Multimodal Foundations (50 Questions)

Full-length, blueprint-weighted practice exam and interactive offline simulator for **Microsoft Exam AI-103: Developing AI Apps and Agents on Azure** (Microsoft Certified: Azure AI Apps and Agents Developer Associate — official study guide effective April 16, 2026).

## Included Files

- **`exam_sim_1.html`** — Self-contained, offline dark-mode interactive Pearson VUE–style exam simulator (`50` original questions, `100`-minute countdown timer, question flag and navigator drawer, three-state answer check with distractor eliminations, and an official 5-domain scaled score report out of `1000` against Microsoft's `700` passing bar). Zero external network calls or dependencies — double-click to open directly in any modern browser.
- **`exam_sim_1_questions.json`** — Complete structured 50-question bank with domain weights, blueprint objective IDs, constraint keywords, code blocks, winning rationales, and per-distractor elimination explanations.
- **`exam_sim_1_rationale_guide.md`** — Clean printable Markdown study guide containing all `50` questions, correct answers, architectural rationales, and distractor breakdowns for offline review.
- **`notes.md`** — Exam AI-103 Simulation #1 blueprint weighting sheet, constraint-first dissection playbook, high-yield architectural decision matrices across all 5 domains, and key exam-day habits.

## Exam Blueprint Coverage (`50 / 50` Questions)

| Domain | Official Weight | Questions | Key Coverage |
|---|---:|---:|---|
| **D1 · Plan & Manage an Azure AI Solution** | 25–30% | **14** (`28%`, `Q01–Q14`) | NorthStar GridWorks Case Study (`Q01–Q05`), Foundry Dev/Prod projects, `DefaultAzureCredential` + `disableLocalAuth=true` + Private Endpoints, Data Zone PTU + Spillover vs Data Zone Standard, Document Prompt Shields (XPIA), SLM right-sizing, HTTP `429` backoff + caching, Log Analytics KQL alerts, Foundry IQ health, GitHub Actions OIDC + `microsoft/ai-agent-evals`, Groundedness + Red Teaming |
| **D2 · Implement Generative AI & Agent Solutions** | 30–35% | **16** (`32%`, `Q15–Q30`) | `azure-ai-projects` v2 `get_openai_client()`, `responses.create`, strict Pydantic `responses.parse(..., text_format=...)`, `previous_response_id` + `reasoning.effort`, RAG citations & abstention, `function_call_output` + `call_id`, Prompt vs Hosted Agents, `PromptAgentDefinition` + `create_version`, Memory Store, MCP Toolboxes, A2A `/.well-known/agent-card.json`, per-tool HITL approvals + recursion caps, Concurrent Fan-Out/Fan-In, Hybrid LLM + rules + bounded reflection, `configure_azure_monitor`, Intent Resolution / Tool Call Accuracy / Task Adherence, offline `azure-ai-evaluation` |
| **D3 · Implement Computer Vision & Multimodal Solutions** | 10–15% | **7** (`14%`, `Q31–Q37`) | `gpt-image-1.5` `alpha=0` mask inpainting, Sora async `/openai/v1/video/generations/jobs` polling, multi-image Responses API visual Q&A, WCAG `alt_text` + `extended_description`, Content Understanding video `generate`/`classify` + Pro/Agentic mode, ordered Visual XPIA defense, C2PA Content Credentials + visual policy enforcement |
| **D4 · Implement Natural Language Processing & Speech Solutions** | 10–15% | **6** (`12%`, `Q38–Q43`) | `TextAnalyticsClient.recognize_pii_entities` -> `redacted_text`, hosted `language-mcp`, Azure Translator Document Translation + custom TSV/XLIFF glossaries, Batch/Fast Transcription + SSML neural speech synthesis + `speech-mcp`, full-duplex Voice Live API (`azure_semantic_vad` + `response.cancel`) + Custom Speech, Live Interpreter API v2 mid-call switching + Personal Voice preservation |
| **D5 · Implement Information Extraction Solutions** | 10–15% | **7** (`14%`, `Q44–Q50`) | Ordered Foundry IQ skillset (`OcrSkill -> MergeSkill -> SplitSkill -> AzureOpenAIEmbeddingSkill + indexProjections`), `WebApiSkill(auth_resource_id=...)` + `chunk_id` `keyword` analyzer, `AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID`, `VectorFilterMode.PRE_FILTER`, Document Intelligence `prebuilt-invoice` / Custom Neural + `< 0.85` confidence review, Content Understanding vs Document Intelligence for embedded charts, `estimate_field_source_and_confidence=True` polygon provenance |

## Authentic Exam Format Mix

- **`5` Case Study Questions** (`NorthStar GridWorks`, `Q01–Q05`)
- **`11` Python SDK / Config Code Completions** (`Q09, Q15, Q16, Q19, Q21, Q28, Q32, Q38, Q45, Q46, Q50`)
- **`8` Multi-Select ("Choose TWO")** (`Q07, Q11, Q14, Q18, Q25, Q29, Q37, Q41`)
- **`3` Ordered-Steps Sequences** (`Q13, Q36, Q44`)
- **`23` Single-Select Architectural Scenarios**

## How to Practice Offline

1. Open `exam_sim_1.html` directly in Chrome, Edge, Firefox, or Safari (no server or internet connection required).
2. Click **Start Exam Simulation #1** to launch a timed `100`-minute run across all `50` questions.
3. For each question, lock onto the highlighted constraint keywords first, commit to your selection, and click **Check Answer** to verify both **Why It Wins** and **Why Distractors Fail** — or complete all `50` questions straight through and click **Finish Exam** to inspect your 5-domain mastery report.
4. Use `exam_sim_1_rationale_guide.md` and `notes.md` to drill any missed objectives before advancing to Simulation #2.
