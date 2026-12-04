# Lesson 8.6 Study Notes — Exam AI-103 Mastery: Architecture Decision Matrix, Exam Traps & Scenario Walkthroughs

**Scope:** Final Core Lesson (`41 / 41`) — Complete synthesis across **Domains 1–5** (`64 / 64` Official Study Guide Objectives) ahead of Section 9's Three Full-Length 50-Question Exam Simulations.

---

## 1. Official 5-Domain Blueprint & Study Share

| Domain | Official Weight | Objectives | Approx. Questions (50Q) | Core Revision Priority |
|---|---:|---:|---:|---|
| **D1. Plan and manage an Azure AI solution** | **25–30%** | 16 (`D1.1`–`D1.16`) | ~14 Qs | PTU + Spillover vs Standard, Keyless RBAC (`disableLocalAuth=True`), Private Endpoints, Prompt Shields (User + Document), Model Router, HTTP 429 backoff |
| **D2. Implement generative AI and agentic solutions** | **30–35%** | 16 (`D2.1`–`D2.16`) | ~16 Qs | `AIProjectClient` v2, `responses.parse` Pydantic outputs, Prompt/Hosted/Workflows/Agent Framework, **MCP** (tools) vs **A2A** (remote agents), OpenTelemetry & GitHub Actions OIDC Evals |
| **D3. Implement computer vision solutions** | **10–15%** | 16 (`D3.1`–`D3.16`) | ~7 Qs | `gpt-image-1.5` mask inpainting (`alpha=0` editable), Sora async video/remix, Multimodal Q&A/alt-text, Content Understanding Image/Video (`generate`/`classify` only), Visual XPIA (OCR -> Prompt Shields) |
| **D4. Implement text analysis solutions** | **10–15%** | 8 (`D4.1`–`D4.8`) | ~6 Qs | Pre-LLM `TextAnalyticsClient.recognize_pii_entities`, `language-mcp`, Azure Translator glossaries & Document Translation, Speech modes (Real-Time/Fast/Batch), SSML speech synthesis, `speech-mcp`, **Voice Live API** (`azure_semantic_vad` + `response.cancel`), `gpt-audio-mini`, Live Interpreter v2 |
| **D5. Implement information extraction solutions** | **10–15%** | 8 (`D5.1`–`D5.8`) | ~7 Qs | Foundry IQ Skillsets (`WebApiSkill` + `authResourceId`, `indexProjections` with `keyword` analyzer on `chunk_id`), `VECTOR_SEMANTIC_HYBRID`, **`VectorFilterMode.PRE_FILTER`**, Document Intelligence (`DocumentContentFormat.MARKDOWN`) vs Content Understanding (`estimateFieldSourceAndConfidence=True`) |

**Key takeaway:** **Domains 1 and 2 together account for 55–65% of Exam AI-103.** Master them first on Days 1–2 of your final countdown.

---

## 2. Five Exam-Day Rules to Carry into Pearson VUE

1. **Prioritize Domains 1 and 2 first** — Together they drive 55–65% of your score. Never let rare edge features steal study time from keyless RBAC, deployment tiers, agent protocols, and evaluation gates.
2. **Spot constraint keywords before reading distractors** — Lock exact pairings:
   - Steady `>=70–80%` load + strict p99 latency SLA -> **PTU + Standard Spillover** (bursty/dev -> **Global Standard** or **Data Zone Standard**).
   - Least-privilege / zero secrets -> **`DefaultAzureCredential` + `disableLocalAuth=True` + Private Endpoints**.
   - Indirect PDF / RAG / image prompt injection -> **Prompt Shields Document Attack** (+ OCR for images).
   - Agent-to-Tool -> **MCP**; Cross-organization Agent-to-Agent -> **A2A** (`/.well-known/agent-card.json`).
   - Strict schema compliance -> **`responses.parse(text_format=PydanticModel)`** + GitHub Actions OIDC eval gates.
   - Targeted photo region editing -> **`gpt-image-1.5`** transparent mask (`alpha=0` editable).
   - Content Understanding video/image fields -> **`generate` / `classify`** (NEVER `extract`, which is documents-only).
   - Customer PII protection -> **`TextAnalyticsClient.recognize_pii_entities` BEFORE the LLM**.
   - Natural mid-sentence barge-in voice -> **Voice Live API WebSocket** (`azure_semantic_vad` + `response.cancel`).
   - Security-trimmed / lockout RAG -> **`VectorFilterMode.PRE_FILTER`** + **`keyword`** analyzer on `chunk_id`.
3. **Choose Azure Content Understanding for multimodal PDFs** — Whenever PDFs embed charts, diagrams, or photos needing semantic Markdown descriptions, choose **Content Understanding** with `estimateFieldSourceAndConfidence=True` so `D(page, polygon)` source spans come back intact.
4. **Pace 90 seconds per question + 25-minute buffer + `<45s` Open-Book Learn rule** — You have `100` minutes for ~50 questions (passing score `>= 700 / 1000`). Bank `25` minutes for multi-tab Case Studies and flagged questions. Use the split-pane **Microsoft Learn** browser strictly to confirm an exact Python SDK class name, enum, parameter spelling, or RBAC role in under 45 seconds — never to learn architecture concepts mid-exam.
5. **Sharpen reflexes in Section 9** — Complete all three full-length 50-question timed exam simulations (`150` walkthrough questions) and try the free **Microsoft Exam Sandbox** before test day.

---

## 3. Live Verified Lab Results (Recorded Snapshot)

- **Mastery Drill (`meridian_exam_mastery_drill.py`, `6.4s` live):** `9/9` Python SDK symbols verified (`azure-ai-projects 2.11.0`, `azure-search-documents 12.1.0`, `azure-ai-documentintelligence 1.0.2`, `azure-ai-contentunderstanding 1.1.0`, `azure-ai-textanalytics 5.4.0`, `azure-ai-contentsafety 1.0.0`, `azure-identity 1.27.1`), `EntraToken=True`, `disableLocalAuth=True`, `7` pay-per-use deployments, `0` paid PTUs, Free Search + Free Semantic (`$0.00/day` idle), `10/10` scenario traps cleared, `64/64` objectives mapped (`VERDICT: PASS`).
- **Readiness Audit (`meridian_exam_readiness_audit.py`, `3.7s` live):** Live keyless posture confirmed, `64/64` objectives verified, `12/12` distractor traps (`T01`–`T12`) verified, 7-day review schedule & open-book Learn rules confirmed (`EXAM READINESS AUDIT: PASS`).

---

## 4. Official Microsoft Learn References

- Study Guide for Exam AI-103: <https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-103>
- Exam Sandbox (Free Pearson VUE interface practice): <https://aka.ms/examdemo>
- Microsoft Certification Free Annual Renewal (opens 6 months prior to expiration): <https://learn.microsoft.com/en-us/credentials/certifications/renew-your-microsoft-certification>
