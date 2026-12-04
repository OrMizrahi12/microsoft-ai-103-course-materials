# Exam AI-103 Study Notes — Lesson 7.2: Multilingual Translation & Domain Customization

## Exam Objectives Covered

- **D4.2 — Detect sentiment, tone, safety issues, and sensitive content:**
  - Run **Azure AI Language** `recognize_pii_entities` **before** any LLM call across German (`de`), Spanish (`es`), and Japanese (`ja`) inputs.
  - Pass `categories_filter=["Person", "PhoneNumber", "Email", "Address"]` so personal identifiers are masked while regulatory standards (such as `OSHA 1910.147`) are preserved verbatim.
  - Combine native multilingual sentiment analysis, English opinion mining (`show_opinion_mining=True`), and **Azure AI Content Safety Text API** (`outputType="EightSeverityLevels"`, scores `0..7` across Hate, SelfHarm, Sexual, and Violence).
- **D4.3 — Translate text with Azure Translator or LLM flows:**
  - Authenticate `TextTranslationClient` (`azure-ai-translation-text==2.0.0`) keylessly with `DefaultAzureCredential`, `resource_id`, and `region="eastus2"`.
  - Auto-detect source languages (`de`, `es`, `ja`) and batch-translate to multiple target languages (`en` + `fr`) in a single per-character request.
  - Use inline **Dynamic Dictionary** tags (`<mstrans:dictionary translation="LOTO">Sperrverfahren</mstrans:dictionary>`) to lock domain terminology verbatim during neural machine translation without training a custom model.
  - Use **LLM translation flows** (`gpt-4.1-mini` via Foundry Responses API) when idioms, tone, operational register, or structured compliance JSON matter more than raw per-character throughput.
- **D4.4 — Customize language model outputs for domain tasks:**
  - Anchor compliance consistency using three layers together: a mandatory verbatim glossary (`LOTO`, `Mechanical Seal`, `PUMP-P14`, `OSHA 1910.147`), a strict 5-prefix domain entity taxonomy (`ASSET`, `COMPONENT`, `STANDARD`, `METRIC`, `HAZARD`), and concrete German/Spanish few-shot input/output pairs enforced via `responses.parse(..., text_format=MeridianComplianceSummary, temperature=0)`.
  - Use **Microsoft Foundry Adaptive LLM** datasets to upload aligned source/target sentence pairs that steer LLM-based translation on domain terminology.

## Live Measured Comparison (Meridian FieldOps)

| Pipeline Stage / Test | Measured Result | Key Takeaway |
|---|---|---|
| Azure Translator + Dynamic Dictionary (3 langs -> `en` + `fr`) | `4,783 ms` · `1,547 chars` · `4/4` glossary locked | Fast per-character scale; renders idioms literally (`"up to our necks in water"`) |
| Multilingual PII Gate + Sentiment + Content Safety | `9` personal fields masked (`DE:3 ES:3 JA:3`) · `0/9` leaks · `ALL 3 SAFE (0..7)` | Targeted `categories_filter` blocks PII pre-LLM without redacting `OSHA 1910.147` |
| `gpt-4.1-mini` Few-Shot Compliance JSON | `8,731 ms` · `3,589 tokens` · `4/4` glossary · strict Pydantic PASS | Natural operational register (`"in deep trouble"`) + structured 5-prefix entities |
| Controlled Glossary Override Audit (`4,145 ms`) | Plain NMT: `2/4` -> Dynamic Dictionary: `4/4` | Inline `mstrans:dictionary` fixes jargon drift immediately |
| Controlled Customization Audit | Zero-Shot: `3,774 ms`, `2/4`, `False/False` -> Few-Shot: `2,537 ms`, `4/4`, `True/True` (`5` entities) | Few-shot grounding improves both schema accuracy and conciseness |

## Exam AI-103 Architecture Decision Matrix (D4.2–D4.4)

| Workload / Exam Requirement | Recommended Azure Service / Pattern | Why It Wins |
|---|---|---|
| Real-time high-volume text across 100+ languages with strict terminology | **Azure Translator Text + Dynamic Dictionary** | Deterministic NMT, per-character pricing, inline glossary lock |
| Whole PDF, Word, or HTML documents preserving visual layout | **Azure Document Translation** (async Blob batch) | Preserves document formatting and structure at batch scale |
| Large aligned parallel domain corpus requiring dedicated NMT | **Custom Translator** | Dedicated neural model trained on parallel domain corpora |
| Idioms, tone, gender, register, or strict structured compliance JSON | **PII Gate -> Few-Shot LLM + Pydantic Schema** (or Foundry **Adaptive LLM**) | Contextual reasoning, natural register, strict schema compliance |

## Five Key Terms to Memorize

1. **Dynamic Dictionary** — Inline `mstrans:dictionary` markup that locks mandatory domain terms inside Azure Translator without custom model training.
2. **Document Translation** — Asynchronous Azure Blob Storage batch translation preserving PDF, Word, and HTML layout.
3. **Custom Translator** — Dedicated custom neural machine translation models trained on large aligned parallel corpora.
4. **Targeted Multilingual PII Redaction** — Running `recognize_pii_entities` with `categories_filter` pre-LLM so personal fields mask cleanly while regulatory standards remain readable.
5. **Few-Shot Glossary Customization** — Grounding LLM outputs with mandatory glossaries, strict entity taxonomies, concrete examples, and Pydantic structured outputs (`responses.parse`).
