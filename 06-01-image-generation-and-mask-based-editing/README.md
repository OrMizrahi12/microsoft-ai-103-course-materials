# Lesson 6.1 — Image Generation, Reference Media & Mask-Based Inpainting in Foundry

**Course:** Microsoft Exam AI-103: Developing AI Apps and Agents on Azure  
**Exam Objectives:**  
- **D3.1** — Generate images from text prompts and reference media  
- **D3.3** — Configure image-editing workflows (inpainting, mask-based edits, prompt-driven modifications)  
- **D3.5** — Select and apply generation/editing controls (`size`, `quality`, `background`, `output_format`, `output_compression`, `moderation`)

## What You Will Build

A complete, keyless Python image studio (`meridian_image_studio.py`) driving Microsoft Foundry's pay-per-image `gpt-image-1.5` deployment via Microsoft Entra ID (`DefaultAzureCredential`, `disableLocalAuth=true`, zero API keys, `$0.00/day` idle compute):

1. **Text-to-Image Generation (`/openai/v1/images/generations`):** Generates a crisp `1024x1024` RGB PNG Pump P-14 Lockout-Tagout (LOTO) diagram (`01_pump_p14_diagram.png`) with `quality="medium"`, `background="opaque"`, `output_format="png"`, and `moderation="auto"`.
2. **Transparent-Background RGBA Asset (`background="transparent"`):** Generates a four-channel RGBA safety shield (`02_loto_badge_transparent.png`) and verifies real transparent pixels (`alpha=0`) automatically using Pillow's alpha channel histogram.
3. **Programmatic RGBA Alpha Mask & Localized Inpainting (`/openai/v1/images/edits` with `image` + `mask`):** Builds an RGBA PNG mask (`03_banner_mask.png`) where `alpha=255` protects the upper schematic (`83.1%`) and `alpha=0` unlocks only `EDIT_BOX` (`16.9%`), flips the bottom amber status banner into an emerald `LOCKED OUT` confirmation (`04_pump_p14_inpainted.png`), and quantifies edit isolation with Pillow `ImageChops.difference`.
4. **Mask-Free Reference-Media Adaptation (`/openai/v1/images/edits` without `mask`):** Recomposes the verified diagram into a `1536x1024` dark-mode landscape control-room placard in compressed JPEG (`output_compression=82`, `05_control_room_placard.jpg`), cutting storage by `~80%` relative to PNG.
5. **Exam AI-103 D3.5 Controls & Model Selection Audit (`--controls-audit`):** Inspects the live Foundry deployment state alongside the full D3.5 controls matrix and `gpt-image-1.5` / `gpt-image-1-mini` vs. `FLUX-1.1-pro` / `FLUX.1-Kontext` model selection trade-offs.

## Files Included

- [`meridian_image_studio.py`](meridian_image_studio.py) — Complete keyless Python image studio implementing all four D3.1/D3.3/D3.5 workflows, Pillow alpha/diff checks, an HTML visual gallery generator, and `--controls-audit`.
- [`.env.example`](.env.example) — Environment variable template for keyless Microsoft Entra ID authentication (zero API keys).
- [`studio_manifest_sample.json`](studio_manifest_sample.json) — Reference JSON manifest from a live verified run on `gpt-image-1.5` (`GlobalStandard`).
- [`notes.md`](notes.md) — Concise Exam AI-103 Objectives D3.1, D3.3, and D3.5 study notes, controls matrix, and key terms.

## Quick Start

1. Copy `.env.example` to `.env` and fill in your Microsoft Foundry resource name, project name, and image deployment (`gpt-image-1.5`).
2. Authenticate via Azure CLI (`az login`) using a Microsoft Entra ID principal with `Cognitive Services OpenAI User` (or equivalent Azure RBAC role) on your Foundry resource.
3. Install dependencies:
   ```bash
   uv pip install openai pillow azure-identity python-dotenv
   ```
4. Place `meridian_image_studio.py` under `apps/` and run all four workflows plus the controls audit:
   ```bash
   uv run python apps/meridian_image_studio.py
   uv run python apps/meridian_image_studio.py --controls-audit
   ```
5. Open `apps/assets/image_studio/gallery.html` in your browser to inspect all five generated assets side by side.

## Exam AI-103 D3.5 Controls Reference

| Control | Key Values | Production & Exam Guidance |
|---|---|---|
| `size` | `1024x1024`, `1536x1024`, `1024x1536`, `auto` | Choose square for diagrams/icons, landscape (`1536x1024`) for placards/widescreen banners, portrait for mobile. |
| `quality` | `low`, `medium`, `high`, `auto` | `medium` balances crisp embedded text with low per-image cost; `low` for drafts; `high` for dense print graphics. |
| `background` | `opaque`, `transparent`, `auto` | Use `transparent` strictly with `png` (or `webp` on generations) to return 4-channel RGBA pixels (`alpha=0`). |
| `output_format` / `output_compression` | `png`, `jpeg` (`0–100`), `webp` | Lossless `png` preserves alpha channels; `jpeg` at compression `~80–85` cuts opaque asset size by ~75–80%. |
| `moderation` | `auto` (default), `low` | Keep `auto` for enterprise safety filtering; use `low` only when explicitly justified and compliant. |
| `mask` on `/images/edits` | RGBA PNG (`alpha=0` edit, `alpha=255` lock) vs. omitted | Provide an RGBA mask to lock surrounding layout; omit `mask` to allow full-canvas reference-media recomposition. |
