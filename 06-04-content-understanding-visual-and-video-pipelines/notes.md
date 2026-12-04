# Exam AI-103 Study Notes — Lesson 6.4: Azure Content Understanding (D3.10–D3.13)

## 1. Custom Image Analyzers (D3.10 & D3.13)
- Extend `prebuilt-image` using `azure-ai-contentunderstanding==1.1.0` (`2025-11-01` GA API).
- Authenticate via `DefaultAzureCredential` (keyless Entra ID; supports `disableLocalAuth: true`).
- Set `enable_ocr=True` for gauges, labels, and placards; keep `disable_face_blurring=False` unless Limited Access approval is granted.
- Register idempotently with `client.begin_create_analyzer(analyzer_id, analyzer, allow_replace=True)`.
- Extract structured fields and component arrays (`DetectedComponents` with name, visual region, observed state) via `begin_analyze_binary(...)`.

## 2. Field Schema Generation Methods (Classic Exam Trap)
| Method | Allowed Base Analyzers | Purpose |
|---|---|---|
| `extract` | **`prebuilt-document` ONLY** | Literal verbatim text spans with character grounding offsets. **Rejected on `prebuilt-image` and `prebuilt-video`.** |
| `classify` | Document, Image, Video, Audio | Closed enum taxonomy (`AlarmSeverity`, `LightingShift`, `LotoSafetyStatus`). |
| `generate` | Document, Image, Video, Audio | Synthesized values, summaries, numbers, and typed component arrays. |

## 3. Two-Stage Segmented Video Workflows & Keyframes (D3.11 & D3.13)
- **Stage 1 (Sub-Analyzer):** `meridian_field_segment_v1` extends `prebuilt-video` with a per-segment field schema (`LightingShift`, `LotoSafetyStatus`, `SceneSummary`, `VisibleComponents`).
- **Stage 2 (Parent Router):** `meridian_field_video_v1` sets:
  - `enable_segment=True`
  - `omit_content=True` (omits monolithic whole-video blob; emits one `AudioVisualContent` record per scene)
  - `content_categories["segment"]` with a natural-language splitting rule pointing `analyzer_id` to `meridian_field_segment_v1`
- **Timestamps returned per segment:** `startTimeMs`, `endTimeMs`, `cameraShotTimesMs`, and `KeyFrameTimesMs`.
- **Downloading extracted keyframes:** Call `client.get_result_file(operation_id, f"keyframes/{ms}")` to retrieve JPEG frames directly from Content Understanding.
- **Model selection tip:** Prefer `gpt-4.1` over `gpt-4.1-mini` for multi-frame video payloads to avoid tighter throughput ceilings.

## 4. Single-Task vs. Pro-Mode vs. Agentic Mode (D3.12)
- **Single-Task Mode (`2025-11-01` GA):** Fast single-pass schema extraction for a single image, video, audio, or document input.
- **Pro-Mode (`2025-05-01-preview`):** Exam AI-103 term for multi-step cross-file reasoning against reference knowledge/SOPs. On live Foundry resources, the `2025-05-01-preview` endpoint is retired (`HTTP 410 Gone`).
- **Agentic Mode (`2026-06-01-preview`):** Live production successor to Pro-Mode. Configure `config.workflow = "agentic"` (resolved as `agentic.2026-06-01-preview`) with completion + embedding models (`gpt-4.1` + `text-embedding-3-large`) to run multi-step cross-evidence verification across image JSON, video JSON, and SOP rules.

## 5. Vision Service Decision Matrix (Exam AI-103)
| Requirement | Best Azure Service |
|---|---|
| Reusable versioned visual schemas, video scene segmentation, downloadable keyframes, cross-file SOP compliance | **Azure Content Understanding** |
| Flexible ad-hoc image Q&A, WCAG alt-text generation, open-ended multi-image reasoning | **Multimodal LLM (Responses API)** |
| Fast deterministic pixel `(x, y, w, h)` bounding boxes and low-latency OCR | **Azure AI Vision 4.0** |
