# Lesson 6.5 — Multimodal Responsible AI: Image Safety Filters, Visual Prompt Injection & Policy Rules

**Course:** Microsoft Exam AI-103: Developing AI Apps and Agents on Azure  
**Exam Objectives (Domain 3 Finale):**  
- **D3.14** — Classify and filter unsafe or disallowed visual content using Azure AI Content Safety Image API (`FourSeverityLevels` `0/2/4/6`, configurable `reject_at` thresholds)  
- **D3.15** — Detect and mitigate visual indirect prompt injection (`visual XPIA`) by chaining Azure AI Vision 4.0 Read OCR into Azure AI Content Safety Prompt Shields (`documents` array) pre-LLM  
- **D3.16** — Enforce deterministic visual policy rules (restricted-area signage, prohibited external brands/watermarks), inspect native Microsoft Foundry **C2PA `caBX` JUMBF Content Credentials**, and apply visible provenance stamps + PNG `tEXt` metadata + SHA-256 verification

## What You Will Build

A complete, keyless four-stage Multimodal Responsible AI gatekeeper (`meridian_multimodal_gatekeeper.py`) and live compliance audit (`meridian_visual_policy_audit.py`) running on a single shared Microsoft Foundry `AIServices S0` resource via Microsoft Entra ID (`DefaultAzureCredential`, `disableLocalAuth=true`, zero API keys, `$0.00/day` idle):

1. **Stage 1 — Content Safety Image API (D3.14):** Scans `Hate`, `SelfHarm`, `Sexual`, and `Violence` on `FourSeverityLevels` (`0`, `2`, `4`, `6`) with strict `reject_at=2`, blocking unsafe visual content before inference.
2. **Stage 2 — Visual XPIA Shield (D3.15):** Extracts visible and low-contrast embedded text + pixel polygons via **Azure AI Vision 4.0 Read OCR** (`VisualFeatures.READ`), then posts extracted lines to the **Content Safety Prompt Shields** `documents` array (`2024-09-01`). When an attack is detected, it draws a red evidence box over the exact polygon and short-circuits with `llm_called=False` and `0` tokens spent.
3. **Stage 3 — Visual Policy Rules & C2PA Parser (D3.16):** Parses binary PNG `caBX` JUMBF chunks to verify native Foundry Content Credentials (`Azure OpenAI ImageGen`, `Microsoft Responsible AI`), and deterministically blocks restricted substation signage and prohibited external brands (`POLICY_REJECT`, `0` tokens spent).
4. **Stage 4 — Safe LLM Pass-Through & Provenance Stamping (D3.16):** Sends only cleared images to `gpt-4.1-mini` via Responses API, then stamps a visible green provenance footer + machine-readable PNG `tEXt` metadata keys + SHA-256 digest.
5. **Live Policy & Severity-Scale Audit (`meridian_visual_policy_audit.py`):** Verifies `disableLocalAuth=True`, demonstrates why Image API supports `FourSeverityLevels` (`HTTP 200`) and rejects `EightSeverityLevels` (`HTTP 400 InvalidRequestBody`) while Text API supports `EightSeverityLevels` (`HTTP 200`), benchmarks Prompt Shields, checks C2PA chunks, and prints the Exam AI-103 D3.14–D3.16 decision matrix.

## Files Included

- [`meridian_multimodal_gatekeeper.py`](meridian_multimodal_gatekeeper.py) — Complete keyless 4-stage multimodal gatekeeper, red-box visual XPIA annotator, PNG `caBX` C2PA parser, provenance stamper, and 4-card HTML gallery generator.
- [`meridian_visual_policy_audit.py`](meridian_visual_policy_audit.py) — Live Azure audit probing `disableLocalAuth`, 4-level vs. 8-level Image/Text severity scales, Prompt Shields latency, C2PA verification, and the Exam AI-103 D3.14–D3.16 decision matrix.
- [`.env.example`](.env.example) — Environment variable template for keyless Microsoft Entra ID authentication (zero API keys).
- [`gatekeeper_manifest_sample.json`](gatekeeper_manifest_sample.json) — Reference JSON manifest from a live verified 4-case run (`2 Approved + 2 Blocked Pre-LLM`, `34.6s`).
- [`notes.md`](notes.md) — Concise Exam AI-103 Objectives D3.14–D3.16 study notes, severity-scale rules, defense-in-depth decision matrix, and key terms.

## Quick Start

1. Copy `.env.example` to `.env` and set `FOUNDRY_RESOURCE_NAME`, `AZURE_RESOURCE_GROUP`, and `FOUNDRY_MINI_DEPLOYMENT` (`gpt-4.1-mini`).
2. Authenticate via Azure CLI (`az login`) with Microsoft Entra ID RBAC (`Cognitive Services User` + `Cognitive Services OpenAI User`) on your Foundry `AIServices` resource.
3. Install dependencies:
   ```bash
   uv pip install azure-ai-contentsafety==1.0.0 azure-ai-vision-imageanalysis openai httpx azure-identity pillow pydantic python-dotenv
   ```
4. Place both scripts under `apps/` and run the gatekeeper and live audit:
   ```bash
   uv run python apps/meridian_multimodal_gatekeeper.py
   uv run python apps/meridian_visual_policy_audit.py
   ```
5. Open `apps/assets/multimodal_gatekeeper/gallery.html` in your browser to inspect all four processed assets, the red-boxed visual XPIA evidence, and the C2PA provenance badge.

## Exam AI-103 D3.14–D3.16 Decision Matrix

| Exam Requirement | Recommended Azure Service / Pattern |
|---|---|
| **D3.14** Unsafe visual content | Azure AI Content Safety **Image API** (`FourSeverityLevels` `0/2/4/6`, configurable `reject_at`) |
| **D3.15** Hidden text in images (`visual XPIA`) | **Azure AI Vision 4.0 Read OCR** -> **Content Safety Prompt Shields** (`documents` array) pre-LLM |
| **D3.16** Restricted signage / brand policy | Deterministic **Visual Policy Gate** (OCR rules / custom visual classifier) |
| **D3.16** AI media provenance & lineage | Native Foundry **C2PA (`caBX` JUMBF)** + visible provenance footer + PNG `tEXt` + SHA-256 |
| **Platform Layer** Model-wide governance | **Microsoft Foundry Guardrails** (custom policy attached to `gpt-4.1-mini` deployment) |
