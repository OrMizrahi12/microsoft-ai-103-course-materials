# Lesson 6.4 — Azure Content Understanding: Image, Video & Pro/Agentic Mode Pipelines

**Exam AI-103 Objectives Covered:**
- **D3.10:** Configure Azure Content Understanding in Foundry Tools to extract visual characteristics
- **D3.11:** Implement video analysis workflows for timestamped segments and keyframes
- **D3.12:** Configure Single-Task, Pro-Mode (exam concept), and Agentic Mode Content Understanding pipelines
- **D3.13:** Identify objects, components, and regions in images and video

## What Is Included
- `meridian_content_understanding_vision.py` — Complete keyless Python script registering and running all three live Content Understanding pipelines plus `--cu-audit`
- `meridian_equipment_image_v1.schema.json` — Custom image analyzer schema extending `prebuilt-image` (`GENERATE` + `CLASSIFY`)
- `meridian_field_video_v1.schema.json` — Two-stage segmented video router (`enable_segment=True`, `omit_content=True`, `content_categories`) + per-segment sub-analyzer
- `meridian_sop_agentic_v1.schema.json` — Multi-step Agentic Mode compliance analyzer (`2026-06-01-preview`, `config.workflow="agentic"`)
- `.env.example` — Environment template (keyless Entra ID, zero API keys)
- `notes.md` — Exam AI-103 D3.10–D3.13 quick-reference study sheet

## Prerequisites
1. Python 3.10+ with `uv` (or `pip`) and Azure CLI (`az login`)
2. A Microsoft Foundry `AIServices` (`S0`) resource with `Cognitive Services User` RBAC assigned to your Entra ID principal (`disableLocalAuth: true`)
3. Model defaults configured on the resource: `gpt-4.1`, `gpt-4.1-mini`, and `text-embedding-3-large`

## Quick Start
```bash
cp .env.example .env
# Edit .env with your Foundry endpoint URL (no API keys required)

uv pip install azure-ai-contentunderstanding==1.1.0 azure-identity httpx python-dotenv

# Run all 3 live Content Understanding pipelines (image, segmented video + keyframes, Agentic Mode compliance)
uv run python meridian_content_understanding_vision.py

# Run the single-screen Exam AI-103 modes, field-methods & service-choice audit
uv run python meridian_content_understanding_vision.py --cu-audit
```
