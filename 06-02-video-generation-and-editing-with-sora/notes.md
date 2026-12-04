# Study Notes — Lesson 6.2: Video Generation & Editing Workflows with Sora in Microsoft Foundry

**Microsoft Exam AI-103 Domain 3 — Implement Generative AI Video & Multimodal Solutions**
- **D3.2:** Generate videos from text prompts and reference media
- **D3.4:** Implement workflows to edit generated videos
- **D3.5:** Select and apply generation and editing controls

---

## 1. Why Video Generation Uses an Async Job Queue

Unlike chat completions, video rendering takes tens of seconds per clip and bills by the generated second. Unguarded synchronous HTTP calls risk timeouts and uncontrolled spend. Production pipelines in Microsoft Foundry follow an asynchronous lifecycle:

1. **Pre-Flight Gate (Local):** Enforce hard caps (`MAX_SECONDS = 4`, allowed resolutions/aspect ratios, and prohibited phrases) before sending any network request.
2. **Submit (`POST`):** Returns immediately with `request_id`, `status_url`, and `response_url`.
3. **Bounded Polling Loop:** Poll `status_url` with an Entra ID Bearer token while tracking elapsed time against `MAX_POLL_SECONDS` (`300s`):
   - `IN_QUEUE` / `queued` -> `IN_PROGRESS` / `in_progress` -> `COMPLETED` / `completed`
   - Fail fast on `FAILED` / `CANCELLED` (for example, a `Microsoft.DefaultV2` Responsible AI content-filter rejection).
4. **Keyless Media Download & Verification:** Fetch `response_url` and the MP4 asset URL with the same Entra ID Bearer header (`disableLocalAuth=true`), then verify codec (`H.264`), dimensions (`1344x768`), frame rate (`24fps`), duration, and audio stream (`AAC 2ch`) automatically with `ffprobe`.

---

## 2. Exam AI-103 Sora (`/openai/v1/videos`) <-> Live Foundry Contract Map

Azure retired `sora-2@2025-12-08` on `2026-11-02` and introduced first-party pay-per-second Foundry video models via `Microsoft.CognitiveServices/Fal.EnableDeploy`. Knowing both API contracts keeps you ready for Exam AI-103 and production deployments:

| Control / Pattern | Exam Sora (`/openai/v1/videos`) | Live Microsoft Foundry (`fal.ai` Video Models) |
|---|---|---|
| **Duration & Cost Cap (D3.5)** | `seconds` (`4`, `8`, `12`) | `duration=4` enforced locally under `MAX_SECONDS=4` |
| **Size & Aspect Ratio (D3.5)** | `size` (`1280x720` landscape / `720x1280` portrait) | `resolution` (`480P`, `768P`, `1080P`) + `aspect_ratio` (`16:9`, `9:16`) |
| **Reference Media — Image-to-Video (D3.2)** | `input_reference` matching target video dimensions | `image_url` (`1280x720` Pillow-resized JPEG data URI) |
| **Video Editing / Remixing (D3.4)** | `client.videos.remix(video_id, prompt=...)` | Extract keyframe via FFmpeg -> `reference-to-video` (`reference_image_urls`) |
| **Async Job Lifecycle** | `queued -> in_progress -> completed` | `IN_QUEUE -> IN_PROGRESS -> COMPLETED` |
| **Safety & Failures (D3.5)** | Responsible AI filter -> `status=failed` | Local pre-flight gate (`PermissionError`, `$0`) + `Microsoft.DefaultV2` RAI |
| **Authentication** | Keyless Microsoft Entra ID (`DefaultAzureCredential`) | Keyless Entra ID Bearer on submit, poll, result, and MP4 download |

---

## 3. Reference Media vs. Video Remixing (D3.2 vs. D3.4)

- **Image-to-Video (`D3.2`):** Anchors frame 1 directly to a reference image (`image_url` / `input_reference`), preserving sharp diagrams, schematics, or brand typography while adding controlled camera motion and ambient animation. Always pre-size reference frames to the target aspect ratio (e.g., `1280x720` via Pillow `LANCZOS`) before encoding.
- **Reference-to-Video / Video Remix (`D3.4`):** Extracts a representative keyframe from an existing clip (`ffmpeg -ss 2.0 -frames:v 1`) and passes it in `reference_image_urls` (or passes `video_id` to `client.videos.remix`). This preserves subject identity and physical continuity (such as Pump P-14 and its yellow Lockout-Tagout padlock) while editing lighting, environment, or style (such as shifting to night-shift amber emergency beacons) without locking frame 1 rigidly.

---

## 4. Selecting a Pay-Per-Second Video Model in Microsoft Foundry (D3.5)

All pay-per-second deployments incur **`$0.00/day` idle compute**:

| Deployment | Typical Rate | Best Fit |
|---|---|---|
| **`Fal-MiniMax-H3-Max`** | `$0.08/s` @ `768P` | Single all-in-one deployment covering `text-to-video`, `image-to-video`, and `reference-to-video` remixing |
| **`Fal-MiniMax-H3-Max-Turbo`** | `$0.04/s` @ `768P` | Rapid prompt iteration and draft previews at 50% lower per-second cost |
| **`Fal-LTX-2.5-Fast`** | `$0.09/s` @ `720P` | Fast multi-shot prototyping |
| **`Fal-Kling-V3-Pro` (DataZoneStandard)** | `$0.12/s` Data Zone | Enterprise compliance workloads requiring US Data Zone processing |

---

## 5. Five Key Terms for Exam AI-103

1. **Async Video Job Queue:** Submit video jobs asynchronously and poll `queued` / `in_progress` / `completed` / `failed` states with bounded timeouts (`MAX_POLL_SECONDS`).
2. **Reference-Media Video Generation:** Anchor visual framing and text legibility using `image_url` or Sora's exact-size `input_reference` (`D3.2`).
3. **Video Remix Workflow:** Iteratively edit lighting, atmosphere, or style with `reference-to-video` or `videos.remix` while preserving subject continuity (`D3.4`).
4. **Pre-Flight Cost & Safety Guardrails:** Validate duration caps, resolution tiers, aspect ratios, and prohibited phrases locally before any billable API call (`D3.5`).
5. **Keyless Media Retrieval:** Enforce `disableLocalAuth=true` and send Microsoft Entra ID Bearer tokens on job creation, status polling, result fetches, and protected MP4 downloads.
