# Lesson 1.3 Notes — Choosing Microsoft Foundry Models, Services & Grounding Strategy

## 1. Model Selection & Benchmarks (D1.1)

- **Quality vs. Cost & Throughput:** Frontier reasoning models top Quality leaderboards but rarely appear on Cost or Throughput podiums. Use the Microsoft Foundry Model Catalog leaderboards and the Model Benchmarks Cost-vs-Quality scatter plot to match each workload to the smallest tier that meets its accuracy bar.
- **Regional Verification:** Always verify regional availability with `az cognitiveservices model list -l <region>` before locking an architecture.
- **Four Practical Model Tiers:**
  1. **SLMs & Mini (`Phi-4-mini-instruct`, `gpt-4.1-mini`, `gpt-4.1-nano`, `gpt-5-nano`):** Sub-second classification, triage, and high-volume routing.
  2. **Balanced + Embeddings (`gpt-5-mini`, `text-embedding-3-large`):** Interactive RAG and enterprise Q&A.
  3. **Reasoning (`o4-mini`, `o3`):** Multi-step audits, planning, and root-cause analysis (avoid for high-volume simple classification because extra thinking tokens raise latency and cost).
  4. **Multimodal, Code & Routing (`gpt-5.4`, `gpt-5.3-codex`, `gpt-image-1.5`, `sora-2`, `gpt-realtime-1.5`, `model-router`):** Vision/media synthesis, code generation, native voice, and dynamic routing.

## 2. Specialized Microsoft Foundry Tools (D1.2)

Exam AI-103 prefers deterministic, task-specific Azure AI Services over general-purpose LLM prompting when you need predictable SLAs, strict compliance, or confidence scores:

- **Azure Content Understanding:** Transforms unstructured documents, images, audio, and video into schema-locked structured Markdown/JSON.
- **Azure AI Document Intelligence:** Deterministic OCR, layout tables, and form field extraction with confidence scores.
- **Azure AI Speech / Voice Live API:** Custom acoustic models, neural voices, speech translation, and full-duplex realtime voice.
- **Azure AI Language + Translator:** Deterministic entity extraction, sentiment, PII redaction, and document translation.
- **Azure AI Content Safety & Prompt Shields:** Moderation for harmful text/media and protection against direct and indirect prompt injections.

## 3. Retrieval & Grounding Strategy (D1.3)

| Strategy | Best Fit |
| :--- | :--- |
| **Foundry IQ (Azure AI Search)** | Enterprise corpora (thousands of SOPs): hybrid BM25 + vector search, semantic ranker, metadata filters, and OCR enrichment skillsets. |
| **File Search** | Small static per-agent file uploads managed inside Foundry Agent Service. |
| **Web IQ** | Live public web grounding (e.g., real-time safety recalls and advisories). |
| **Document Intelligence** | Structured forms, invoices, and tables needing deterministic confidence scores. |
| **Content Understanding** | Mixed multimodal sources (PDFs, photos, audio, video segments) mapped to a strict schema. |

## 4. Agent Memory, Tools & Protocols (D1.4)

- **Memory Buckets:**
  - *Short-term conversation state:* Active multi-turn thread inside Foundry Agent Service or the Responses API.
  - *Persistent memory store:* Retains user preferences and historical context across separate sessions.
- **Tool Integration Progression:**
  1. **Built-in tools** (Code Interpreter, File Search) for standard sandboxes.
  2. **Custom Python functions** for in-process application logic.
  3. **OpenAPI 3.0 specs** for enterprise REST APIs secured with Microsoft Entra ID or OAuth.
  4. **MCP (Model Context Protocol)** for standardized, dynamic **agent-to-tool** discovery across services and IDEs.
  5. **A2A (Agent2Agent)** for **agent-to-agent** discovery (via Agent Cards) and delegation across team or organizational boundaries.

## Key Terms

- **Small Language Model (SLM):** Compact model delivering low latency and strong unit economics for bounded tasks like triage and routing.
- **Foundry IQ:** Azure AI Search grounding layer combining BM25 keywords, vectors, semantic rerankers, and OCR enrichment.
- **File Search:** Lightweight managed vector store for small per-agent file uploads.
- **Web IQ:** Real-time public web grounding for live information.
- **Azure Content Understanding:** Schema-locked multimodal extraction across documents, images, audio, and video.
- **MCP vs. A2A:** MCP connects an agent to external tools and data servers; A2A connects autonomous agents across boundaries via Agent Cards.

## Self-Check Questions

1. Why should a 50,000-ticket/day 5-way classification pipeline use `Phi-4-mini-instruct` or `gpt-4.1-mini` instead of `o3`?
2. When does **Foundry IQ** clearly beat **File Search** for technical SOPs?
3. Which protocol handles dynamic discovery of external tools (**MCP**), and which handles cross-organization delegation between independent agents (**A2A**)?
