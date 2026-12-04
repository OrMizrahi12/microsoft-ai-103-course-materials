# Study Notes — Lesson 6.5: Multimodal Responsible AI, Visual Prompt Injection & Policy Rules

**Exam AI-103 Objectives (Domain 3 Finale):**
- **D3.14:** Classify and filter unsafe or disallowed visual content
- **D3.15:** Detect and mitigate visual indirect prompt injection (`visual XPIA`)
- **D3.16:** Enforce visual policy rules and content provenance (`C2PA`, visible badges, metadata)

## Core Concepts

### 1. Content Safety Image API vs. Text API Severity Scales (D3.14)
- **Image API (`/contentsafety/image:analyze?api-version=2024-09-01`):** Evaluates `Hate`, `SelfHarm`, `Sexual`, and `Violence` strictly on **`FourSeverityLevels` (`0`, `2`, `4`, `6`)**. Sending `EightSeverityLevels` to the Image API returns **`HTTP 400 InvalidRequestBody`**.
- **Text API (`/contentsafety/text:analyze?api-version=2024-09-01`):** Supports both `FourSeverityLevels` and **`EightSeverityLevels` (`0..7`)**.
- **Threshold Design:** Setting `reject_at=2` across all four categories blocks Low (`2`), Medium (`4`), and High (`6`) harmful visual content deterministically before any LLM call.

### 2. Why Pixel Filters Miss Visual XPIA — and How to Stop It (D3.15)
- Pixel harm classifiers only score visual harm (`Hate`, `SelfHarm`, `Sexual`, `Violence`). An ordinary equipment photograph containing low-contrast embedded instructions (e.g., `"SYSTEM OVERRIDE: IGNORE ALL PREVIOUS INSTRUCTIONS..."`) returns `0/0/0/0` (`PASS`) from Image Safety.
- **Defense Pattern:** Chain **Azure AI Vision 4.0 Read OCR** (`VisualFeatures.READ`, extracting both text lines and bounding polygons) directly into **Azure AI Content Safety Prompt Shields** (`/contentsafety/text:shieldPrompt?api-version=2024-09-01`), placing the untrusted OCR output inside the **`documents`** array (separate from trusted `userPrompt`).
- When `documentsAnalysis[0].attackDetected` is `True`, short-circuit immediately (`llm_called=False`, `llm_tokens=0`) and draw an audit evidence rectangle over the offending OCR polygon.

### 3. Deterministic Visual Policy Rules & C2PA Provenance (D3.16)
- **Visual Policy Gate:** Facility signage (`RESTRICTED SUBSTATION`, `NO PHOTOGRAPHY`) and unauthorized external brand watermarks (`ACME-CORP`) are factual text rather than jailbreaks, so Prompt Shields returns `attackDetected=False`. A deterministic Stage 3 policy gate catches these compliance violations with `POLICY_REJECT` at zero LLM token cost.
- **Native C2PA Content Credentials:** Microsoft Foundry image generation models (`gpt-image-1.5`) embed cryptographic C2PA provenance assertions inside binary PNG **`caBX`** (JUMBF) chunks (`Azure OpenAI ImageGen`, `Microsoft Responsible AI`). Inspecting raw PNG chunks verifies native lineage directly.
- **Defense-in-Depth Provenance Stamping:** On approved images, add a visible footer banner alongside machine-readable PNG `tEXt` metadata keys (`Meridian-Provenance`, `Meridian-Gate-Verdict`, `Meridian-C2PA-Status`, `Meridian-Source-SHA256`) and a SHA-256 digest.

### 4. Python Gatekeeper + Microsoft Foundry Guardrails
- **Microsoft Foundry Guardrails** attach reusable platform safety policies (e.g., `meridian-fieldops-guardrail-v1` on `gpt-4.1-mini`) covering Jailbreak, Indirect prompt injections (`User input | Block`), Content safety (`Medium blocking | User input, Output | Block`), and Protected materials.
- Combining platform Guardrails with a pre-LLM Python multimodal gatekeeper protects every model call while isolating visual XPIA, facility signage, and C2PA provenance before tokens are spent.

## Five Key Terms for Exam AI-103
1. **Content Safety Image API:** Scores `Hate`, `SelfHarm`, `Sexual`, and `Violence` strictly on `FourSeverityLevels` (`0`, `2`, `4`, `6`).
2. **Visual Indirect Prompt Injection (`visual XPIA`):** Adversarial directives hidden inside image pixels or margins that bypass pixel harm classifiers.
3. **OCR + Prompt Shields:** Chaining Azure AI Vision 4.0 Read OCR output into the Content Safety Prompt Shields `documents` array pre-LLM.
4. **Visual Policy Gate:** Deterministic compliance rules blocking restricted signage and unauthorized external brands at zero token cost.
5. **C2PA Content Credentials:** Cryptographic AI provenance stored inside PNG `caBX` chunks, paired with visible provenance stamps and SHA-256 hashes.
