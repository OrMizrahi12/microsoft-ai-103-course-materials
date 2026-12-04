# Lesson 6.3 — Multimodal Visual Understanding: Visual Q&A, Captions, Objects & Accessibility Alt-Text

**Course:** Microsoft Exam AI-103 — Developing AI Apps and Agents on Azure  
**Objectives Covered:**
- **D3.6:** Analyze visual context using multimodal models (single & multi-image inputs, `detail="low"` vs. `detail="high"` token budgets)
- **D3.7:** Produce concise and detailed captions for single and multiple images
- **D3.8:** Implement question-answering grounded in visual evidence with clean abstention
- **D3.9:** Generate accessibility-compliant alt-text (`<= 125` characters) and extended descriptions
- **D3.13:** Identify objects, components, or regions using Azure AI Vision Image Analysis 4.0 pixel bounding boxes

---

## What Is in This Kit

| File | Purpose |
|---|---|
| `meridian_vision_inspector.py` | Complete keyless Python pipeline sharing one `DefaultAzureCredential` across the Microsoft Foundry Responses API (`gpt-4.1`, `gpt-4.1-mini`) and Azure AI Vision Image Analysis 4.0 (`ImageAnalysisClient`). Runs all four multimodal workflows (WCAG 2.2 alt-text + programmatic validator, 3-image BEFORE/AFTER/GAUGE comparison + `detail="low"` vs. `detail="high"` token probe, grounded visual Q&A with `NOT_VISIBLE_IN_IMAGE` abstention, and Vision 4.0 `OBJECTS`/`READ`/`TAGS`/`SMART_CROPS` pixel bounding-box annotation with Pillow + HTML gallery), plus `--vision-audit` for Exam AI-103 architecture verification. |
| `.env.example` | Environment variable template for keyless Microsoft Entra ID authentication (`DefaultAzureCredential` — no API keys required). |
| `notes.md` | Exam AI-103 D3.6–D3.9 & D3.13 study sheet: multimodal LLM vs. Azure AI Vision 4.0 decision matrix, `detail="low"` vs. `detail="high"` token math, Base64 data URI vs. Blob SAS transport, WCAG 2.2 alt-text validation rubric, and grounded abstention design patterns. |

---

## Prerequisites

1. **Python 3.11+** with `uv` (or `pip`)
2. **Azure CLI** signed in (`az login`) with **Cognitive Services OpenAI User** and **Cognitive Services User** RBAC roles on your Microsoft Foundry `AIServices` resource (`disableLocalAuth=true`)
3. An existing Microsoft Foundry `AIServices` (`S0`) resource with `gpt-4.1` and `gpt-4.1-mini` deployed (pay-per-call, `$0.00/day` idle)
4. Sample PNG images placed under `assets/image_studio/` and `assets/` (or point `BEFORE_IMG`, `AFTER_IMG`, and `GAUGE_IMG` at your own PNG files)

---

## Quick Start

1. Copy `.env.example` to `.env` and fill in your Microsoft Foundry resource name, endpoint, and model deployment names:
   ```bash
   cp .env.example .env
   ```
2. Install the required packages:
   ```bash
   uv pip install openai azure-ai-vision-imageanalysis azure-identity pydantic pillow python-dotenv
   ```
3. Run all four live multimodal vision & bounding-box workflows:
   ```bash
   uv run python meridian_vision_inspector.py
   ```
4. Run the live Exam AI-103 D3.6–D3.9 & D3.13 architecture and control audit:
   ```bash
   uv run python meridian_vision_inspector.py --vision-audit
   ```

---

## Security & Privacy Notes

- **Keyless Entra ID Only:** One `DefaultAzureCredential` authenticates both the OpenAI Responses API client (via `get_bearer_token_provider` against `https://cognitiveservices.azure.com/.default`) and Azure AI Vision `ImageAnalysisClient` with `disableLocalAuth=true`.
- **Private Image Transport:** Local PNG files are encoded inline as Base64 data URIs (`data:image/png;base64,...`) rather than exposed through public URLs. For images already stored in Azure Blob Storage, generate short-lived, read-only SAS URLs.
- **Zero-Hallucination Grounding:** Always pair strict system prompts with structured Pydantic schemas (`answerable: bool`, `answer: str`, `visual_evidence: str`) so out-of-frame queries return literal `NOT_VISIBLE_IN_IMAGE`.
