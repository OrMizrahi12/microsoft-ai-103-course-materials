# Lesson 6.2 — Video Generation & Editing Workflows with Sora in Microsoft Foundry

**Course:** Microsoft Exam AI-103 — Developing AI Apps and Agents on Azure  
**Objectives Covered:**
- **D3.2:** Generate videos from text prompts and reference media (text-to-video and image-to-video)
- **D3.4:** Implement workflows to edit generated videos (video remixing and reference-guided continuity)
- **D3.5:** Select and apply generation and editing controls (duration, resolution, aspect ratio, prompt expansion, seed, Responsible AI guardrails, and cost caps)

---

## What Is in This Kit

| File | Purpose |
|---|---|
| `meridian_sora_studio.py` | Complete keyless Python async video studio authenticating via Microsoft Entra ID (`DefaultAzureCredential`) with pre-flight cost/safety guardrails (`MAX_SECONDS=4`, `BLOCKED_SAFETY_POLICY`), text-to-video (`D3.2`), Pillow `1280x720` reference-frame image-to-video (`D3.2`), FFmpeg keyframe extraction + `reference-to-video` night-shift remix (`D3.4`), Entra-authenticated MP4 downloads + `ffprobe` stream verification, and `--video-audit` (`D3.5` Sora-to-Foundry contract & model selection audit). |
| `.env.example` | Environment variable template (keyless Entra ID via `DefaultAzureCredential` — no API keys required). |
| `sora_manifest_sample.json` | Reference manifest from a verified 3-clip `768P` H.264 + AAC stereo run (`BLOCKED_SAFETY_POLICY ($0 spent)` + `01_pump_loto_t2v.mp4`, `02_placard_i2v.mp4`, `03_pump_night_remix.mp4`). |
| `notes.md` | Exam AI-103 D3.2, D3.4 & D3.5 study sheet: async video lifecycle, Exam Sora (`/openai/v1/videos`) to live Microsoft Foundry (`fal.ai` pay-per-second) parameter mapping, reference media & remix patterns, pre-flight cost/safety guardrails, and Foundry video model selection. |

---

## Prerequisites

1. **Python 3.11+** with `uv` (or `pip`) and **`ffmpeg` / `ffprobe`** installed on your `PATH`
2. **Azure CLI** signed in (`az login`) with **Azure AI User** / **Cognitive Services User** RBAC on your Microsoft Foundry resource (`disableLocalAuth=true`)
3. A deployed pay-per-second Microsoft Foundry video model (such as `Fal-MiniMax-H3-Max`, `$0.00/day` idle compute)
4. Optional reference image from Lesson 6.1 (`assets/image_studio/05_control_room_placard.jpg`) for the image-to-video workflow

---

## Quick Start

1. Copy `.env.example` to `.env` and fill in your Microsoft Foundry resource, project, and video deployment name:
   ```bash
   cp .env.example .env
   ```
2. Install dependencies:
   ```bash
   uv pip install httpx pillow azure-identity python-dotenv
   ```
3. Run the pre-flight safety check and all three async cloud video workflows end to end:
   ```bash
   uv run python meridian_sora_studio.py
   ```
4. Run the live Video Controls, Lifecycle & Cost Audit (`D3.2 / D3.4 / D3.5`):
   ```bash
   uv run python meridian_sora_studio.py --video-audit
   ```

---

## Security & Cost Controls

- **Keyless Entra ID End to End:** `DefaultAzureCredential` supplies a Bearer token for `https://cognitiveservices.azure.com/.default` across job submission (`POST`), status polling (`status_url`), result retrieval (`response_url`), and protected MP4 downloads (`asset_url`).
- **Pre-Flight Cost & Safety Guardrails:** `enforce_guardrails()` validates `MAX_SECONDS=4`, `ALLOWED_RESOLUTIONS={"480P", "768P"}`, `ALLOWED_ASPECTS={"16:9", "9:16"}`, and `BLOCKED_TERMS` locally before any billable HTTP call executes.
- **Zero Idle Compute:** Pay-per-second Global Standard and Data Zone Standard video deployments bill strictly per generated second (`$0.00/day` idle).
