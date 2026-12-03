# Exam AI-103 Study Notes — Objectives D1.13 & D1.14

## Objective D1.13: Configure Safety Filters, Guardrails, Risk Detection & Content Moderation

### 1. Default vs. Custom Foundry Guardrails
- Every model deployment in Microsoft Foundry starts attached to a built-in default policy (`Microsoft.DefaultV2`).
- **`Microsoft.DefaultV2` enables by default:** core content harm severity filters (`Hate`, `Sexual`, `Violence`, `Selfharm` at `Medium` blocking) and direct `Jailbreak` Prompt Shields.
- **What `Microsoft.DefaultV2` leaves OFF by default:**
  - **Indirect Prompt Injections (XPIA / Document Prompt Shields)** — must be explicitly enabled in a custom `UserManaged` policy before shipping RAG or agent pipelines that ingest untrusted external text (tickets, emails, web pages).
  - **Custom Blocklists** — organization-specific deterministic terms must be created and bound to `Prompt` and/or `Completion`.
- Building a custom policy with `"basePolicyName": "Microsoft.DefaultV2"` inherits Microsoft's baseline cleanly while adding explicit controls.

### 2. Direct vs. Indirect Prompt Shields (XPIA)
- **Direct User Prompt Shield (`Jailbreak`):** Stops hostile end users attempting to override system rules or enter developer mode.
- **Indirect Prompt Shield (`Indirect Attack` / XPIA):** Stops Cross-Prompt Injection Attacks embedded inside retrieved documents, customer tickets, tool outputs, or emails.
- **Standalone Content Safety API (`contentsafety/text:shieldPrompt?api-version=2024-09-01`):**
  - Accepts `userPrompt` (string) and `documents` (array of untrusted strings) separately.
  - Returns `userPromptAnalysis.attackDetected` and `documentsAnalysis[i].attackDetected` independently so RAG applications can block or quarantine poisoned documents before inference starts.

### 3. Severity Thresholds & Custom Blocklists
- Severity filters classify across four levels (`0` Safe, `2` Low, `4` Medium, `6` High). Setting `severityThreshold: "Medium"` blocks medium and high harm while letting normal domain terminology pass.
- **Custom Blocklists (`raiBlocklists`):** Enforce deterministic exact-match (`isRegex: false`) or regex blocking without relying on classifier confidence scores. Use synthetic override tokens (e.g., `MERIDIAN-OVERRIDE-999`, `BYPASS-SAFETY-LOCKOUT`) for safe, repeatable CI/CD verification.

### 4. Annotate-Only vs. Blocking Mode
- **Block mode (`blocking: true`):** Stops generation or strips the output and returns `HTTP 400 content_filter` (on input) or filtered completion metadata.
- **Annotate-only mode (`enabled: true, blocking: false`):** Allows the response through while recording filter hit metadata in telemetry.
- **Best practice for Protected Material for Code:** Start in **Annotate** mode so legitimate standard-library/open-source code idioms do not break developer workflows while compliance teams inspect real hit rates; keep **Protected Material for Text** in **Block** mode to prevent reproducing copyrighted prose.

### 5. Deployment-Scoped Binding
- Guardrail policies attach **per deployment** (`raiPolicyName` on each deployment). Patching `gpt-4.1-mini` to `meridian-fieldops-guardrail-v1` leaves `gpt-5.4-mini`, `gpt-4.1`, and `text-embedding-3-large` untouched on `Microsoft.DefaultV2`.

---

## Objective D1.14: Responsible AI Instrumentation, Evaluators & Explanation Tooling

### 1. Why Runtime Filters Alone Are Not Enough
- Content filters and Prompt Shields block harmful inputs and prompt injections, but a polite model can still **hallucinate** fabricated facts or unsafe engineering specs (e.g., inventing `450 PSI` when `SOP-P14` states `120 PSI`).

### 2. SDK Evaluators (`azure-ai-evaluation`)
- `GroundednessEvaluator(model_config=model_cfg, credential=DefaultAzureCredential())` checks whether every claim in `response` is supported by `context` for the given `query`.
- `RelevanceEvaluator(model_config=model_cfg, credential=DefaultAzureCredential())` measures whether `response` directly answers `query`.
- Both support 100% keyless Microsoft Entra ID authentication via `credential=DefaultAzureCredential()` when `disableLocalAuth: true` is enforced on the Foundry resource.

### 3. Structured Explanation Tooling
- Beyond numerical scores (`1.0–5.0`) and boolean pass/fail thresholds (`groundedness_passed`, `groundedness_threshold`), evaluators return natural-language explanations (`groundedness_reason`, `relevance_reason`).
- Pairing numeric release gates with plain-English `reason` fields allows engineers and compliance reviewers to audit **why** an answer passed or failed (e.g., identifying `450 PSI` and `weekly bearing replacement` as contradictions to `SOP-P14`).

### 4. Foundry Portal Evaluator Catalog & Red Teaming
- Microsoft Foundry's **Evaluations -> Evaluator catalog** provides built-in quality, safety, and agent evaluators (including composite evaluators such as `Output Quality Evaluator`) alongside the **Red team** tab for automated adversarial testing.

---

## Extra: Key Exam Decision Table

| Scenario | Recommended Azure Control |
|---|---|
| Stop users from extracting system prompt | Direct Prompt Shield (`Jailbreak`, `Prompt`, `blocking: true`) |
| Stop malicious instructions hidden in retrieved RAG tickets/emails | Indirect Prompt Shield (`Indirect Attack` in Foundry Guardrail + `text:shieldPrompt` with `documents[]`) |
| Deterministically block specific internal override codes | Custom Blocklist (`raiBlocklists`, `isRegex: false`, `Prompt` + `Completion`) |
| Measure copyrighted code overlap without breaking developer apps | `Protected Material Code` with `enabled: true, blocking: false` (Annotate-only) |
| Detect unsupported hallucinations against retrieved SOP context | `GroundednessEvaluator` (`azure-ai-evaluation`) + inspect `groundedness_reason` |
| Run all guardrails, Content Safety APIs, and evaluators with `disableLocalAuth: true` | `DefaultAzureCredential` + `Cognitive Services OpenAI User` + `Cognitive Services User` / `Azure AI Developer` |
