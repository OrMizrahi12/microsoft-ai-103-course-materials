# Exam AI-103 Study Notes — Lesson 7.1 (Domain 4: Objectives D4.1 & D4.2)

## Objectives Covered

- **D4.1:** Extract entities, topics, summaries, and structured JSON using generative prompting (`gpt-4.1-mini` Responses API + Pydantic) and Foundry Tools (Azure AI Language SDK & Hosted Azure Language MCP).
- **D4.2:** Detect sentiment, tone, safety issues, and sensitive content (Azure AI Language Sentiment Analysis with Opinion Mining, PII Detection & Redaction pre-LLM, Azure AI Content Safety Text API).

---

## Core Architecture: Deterministic First, Generative Second

1. **Keyless Entra ID Foundation (`disableLocalAuth=true`):**
   - One `AIServices S0` resource serves Azure AI Language SDK (`TextAnalyticsClient`), Content Safety Text API, `gpt-4.1-mini` Responses API, and Hosted Azure Language MCP (`/language/mcp?api-version=2025-11-15-preview`).
   - Always replace starter-snippet `AzureKeyCredential` with `DefaultAzureCredential` in production.

2. **PII-Before-LLM Compliance Gate:**
   - Call `client.recognize_pii_entities([raw_text])` **before** summarization or LLM calls.
   - Redacting 7 sensitive spans (`Person`, `PersonType`, `Organization`, `DateTime`, `PhoneNumber`, `Email`, `Address`) takes ~200 ms and guarantees `0/4` personal markers ever cross the generative boundary.

3. **Deterministic NLP vs Generative Reasoning (D4.1):**
   - **Azure AI Language SDK:** Sub-second, 100% deterministic (`Exact Match=True` across repeated runs). Ideal for fixed entity categories (`recognize_entities`), topic extraction (`extract_key_phrases`), and compliant PII masking.
   - **Extractive vs Abstractive Summarization:**
     - `begin_extract_summary`: returns verbatim sentences lifted directly from the source document (best when exact quotes/citations matter).
     - `begin_abstract_summary`: generates concise paraphrased synthesis (best for executive summaries).
   - **Responses API Strict Pydantic JSON (`responses.parse`):** Enforces custom domain schemas (`MeridianTicketReport`) and root-cause/action reasoning over already-redacted text. Even with `Schema=True`, generative prose varies across runs at `temperature > 0` (`Prose Identical=False`).

4. **Sentiment, Opinion Mining & Content Safety (D4.2):**
   - `analyze_sentiment([text], show_opinion_mining=True)` resolves mixed documents by tying opinions to specific targets (e.g., overall `MIXED` with `pump seal -> negative (terrible)` vs `dispatch response -> positive (fast, helpful)`).
   - **Content Safety Text API** (`/contentsafety/text:analyze?api-version=2024-09-01`) with `outputType="EightSeverityLevels"` scores `Hate`, `SelfHarm`, `Sexual`, and `Violence` on `0..7` (`0` safe; hostile escalation sample flags at `Violence=5`).

5. **Hosted Azure Language MCP Server:**
   - Endpoint: `https://<resource>.cognitiveservices.azure.com/language/mcp?api-version=2025-11-15-preview`
   - Uses `mcp.client.streamable_http.streamable_http_client` + `ClientSession` with a keyless Entra ID Bearer token (`https://cognitiveservices.azure.com/.default`).
   - Dynamically discovers **11 managed NLP tools** (`redact_pii_from_text`, `extract_named_entities_from_text`, `detect_sentiment_from_text`, `extract_key_phrases_from_text`, `summarize_text`, `detect_language_from_text`, `redact_pii_from_document`, `get_answers_from_text`, `extract_healthcare_entities_from_text`, `detect_intent`, `get_answers_from_knowledge_base`) with zero custom REST wrappers.

---

## Exam AI-103 D4.1–D4.2 Quick Decision Matrix

| Requirement | Recommended Azure Service / Pattern | Why |
|---|---|---|
| Deterministic sub-second NER & key phrases | **Azure AI Language SDK** (`recognize_entities`, `extract_key_phrases`) | 100% repeatable, low latency, predictable cost |
| Verbatim quotes vs paraphrased summaries | `begin_extract_summary` vs `begin_abstract_summary` | Verbatim source sentences vs generative synthesis |
| Custom strict JSON schema on tickets with PII | **PII Redaction Gate -> `gpt-4.1-mini` Responses API (`responses.parse`)** | Prevents PII leakage while enforcing Pydantic schema |
| Aspect-level tone + harm moderation | **Opinion Mining** (`show_opinion_mining=True`) + **Content Safety Text** (`EightSeverityLevels`) | Separates mixed target opinions and screens `0..7` harm |
| Dynamic agent access to Azure NLP tools | **Hosted Azure Language MCP** (`/language/mcp`) | Runtime `list_tools()` over Streamable HTTP with Entra ID |
