# Study Notes — Lesson 6.1: Image Generation, Reference Media & Mask-Based Inpainting in Foundry

**Exam AI-103 Objectives:**
- **D3.1:** Generate images from text prompts and reference media
- **D3.3:** Configure image-editing workflows (inpainting, mask-based edits, prompt-driven modifications)
- **D3.5:** Select and apply generation/editing controls

## Core Concepts

### 1. Keyless Microsoft Foundry Image Client (`/openai/v1/`)
- When `disableLocalAuth=true` is enforced on a Microsoft Foundry resource, API keys are disabled in both SDK calls and the Foundry Portal (`API Key authentication is disabled`).
- Authenticate with `DefaultAzureCredential()` + `get_bearer_token_provider(credential, "https://cognitiveservices.azure.com/.default")` passed as `api_key` to `OpenAI(base_url="https://<resource>.openai.azure.com/openai/v1/")`.
- Deploying `gpt-image-1.5` on `GlobalStandard` uses pay-per-image billing with `$0.00/day` idle compute cost.

### 2. Text-to-Image vs. Transparent RGBA Assets (`/images/generations`)
- Standard posters and diagrams use `background="opaque"` with `output_format="png"` (`RGB` mode).
- Layered UI icons, logos, and badges require `background="transparent"` paired with `output_format="png"` (lossless 4-channel `RGBA`).
- Validate real transparency programmatically by inspecting `im.getchannel("A").histogram()[0]` in Pillow rather than assuming an image has transparent pixels.

### 3. Mask-Based Inpainting vs. Mask-Free Reference Adaptation (`/images/edits`)
- **Mask-Based Inpainting (localized edit):** Pass both `image` and an RGBA PNG `mask` of identical dimensions. Pixels with **`alpha=255` are locked**; pixels with **`alpha=0` are unlocked** for regeneration. Verify spatial isolation with Pillow `ImageChops.difference` (high mean diff inside the mask box, low diff in the preserved region).
- **Reference-Media Adaptation (full-canvas restyle/reformat):** Call `client.images.edit` with `image` as the reference input and **omit `mask`**. The model preserves visual identity while adapting layout, theme, and aspect ratio (e.g., `1024x1024` square PNG -> `1536x1024` landscape JPEG at `output_compression=82`).

### 4. Exam AI-103 Model Selection: GPT-Image vs. FLUX
- **`gpt-image-1.5`:** Primary choice when a workload needs legible embedded text, native RGBA mask inpainting, transparent PNG output, or multi-image/reference editing on `/openai/v1/`.
- **`gpt-image-1-mini`:** Lower cost and latency for high-volume drafts, thumbnails, or simple icons using the same API schema.
- **`FLUX-1.1-pro`:** Choose when photorealistic lighting, photography aesthetics, or artistic visual style lead the requirement.
- **`FLUX.1-Kontext`:** Choose for context-aware image editing inside the FLUX family.

## Five Key Terms for Exam AI-103
1. **Keyless Foundry Image Client:** OpenAI v1 SDK targeting `/openai/v1/` with `DefaultAzureCredential` and `disableLocalAuth=true`.
2. **RGBA Alpha Mask:** Four-channel PNG mask where `alpha=0` defines the editable inpainting zone and `alpha=255` locks existing pixels.
3. **Reference-Media Adaptation:** Calling `/images/edits` with a reference image and no mask to recompose layout, style, or aspect ratio.
4. **Generation Controls (D3.5):** Explicit parameters (`size`, `quality`, `background`, `output_format`, `output_compression`, `moderation`) controlling fidelity, transparency, safety, and storage cost.
5. **GPT-Image vs. FLUX Selection:** Matching model families to requirements (`gpt-image-1.5` for text/transparency/masks vs. `FLUX` for photorealism).
