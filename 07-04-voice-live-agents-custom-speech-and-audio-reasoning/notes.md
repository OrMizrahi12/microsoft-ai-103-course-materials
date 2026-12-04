# Study Notes — Lesson 7.4: Speech as an Agent Modality (Exam AI-103 Objectives D4.6 & D4.7)

## Keyless Entra ID Architecture (Shared Foundry `AIServices S0`)
- **Zero API keys:** Enforce `disableLocalAuth = true` on your Microsoft Foundry `AIServices` resource and authenticate every modality via `DefaultAzureCredential`.
- **Two OAuth scopes:**
  - `https://ai.azure.com/.default` — Microsoft Foundry **Voice Live WebSocket** (`/voice-live/realtime?api-version=2025-10-01&model=gpt-realtime-mini`). Note that Foundry's portal starter snippet imports `AzureKeyCredential`; replace it with `DefaultAzureCredential` whenever `disableLocalAuth = true`.
  - `https://cognitiveservices.azure.com/.default` — Speech-to-Text REST API v3.2, Azure Speech SDK (`aad#<resourceId>#<token>`), and Azure OpenAI Chat Completions (`gpt-audio-mini`, `gpt-4.1-mini`).
- **Idle cost hygiene:** Pay-per-use `GlobalStandard` deployments (`gpt-realtime-mini`, `gpt-audio-mini`, `gpt-4.1-mini`) and `0` deployed Custom Speech hosting endpoints keep idle cost at **`$0.00/day`**.

## Objective D4.6 — Voice Live API vs. Cascaded Speech Pipelines
- **Cascaded pipeline (Lesson 7.3):** Fast Speech-to-Text -> LLM reasoning -> SSML speech synthesis. Best when you need inspectable intermediate transcripts, deterministic guardrails between stages, or fine-grained SSML prosody, but adds multi-second end-to-end latency (`12,369 ms` baseline).
- **Voice Live API (Full-Duplex WebSocket):** Streams 24 kHz PCM16 audio directly in both directions through one persistent connection:
  - `session.update` configures `input_audio_format: "pcm16"`, `output_audio_format: "pcm16"`, `azure_deep_noise_suppression`, `server_echo_cancellation`, neural voice output (`en-US-Ava:DragonHDLatestNeural`), and `turn_detection.type = "azure_semantic_vad"` with `interrupt_response: true`.
  - **Measured speedup:** `399 ms` time to first audio byte (`31.0x` faster than cascaded).
  - **Live barge-in:** Send `response.cancel` + `input_audio_buffer.clear` while assistant audio is streaming (`142 ms` cancellation ack, `479 ms` Turn 2 TTFAB).
  - **Foundry Portal:** `Azure Speech - Voice Live` Playground exposes Generative AI Model (`GPT Realtime`), Response instruction, temperature, `Proactive engagement`, `Call service` code view, and `Add to agent`.

## Objective D4.6 — Vocabulary Adaptation: `PhraseListGrammar` vs. Custom Speech
- **Start with `PhraseListGrammar` (zero training, `$0/hr`):** Injects domain terms (`MCC-4B-P14`, `Gleitringdichtung`, `OSHA 1910.147`, `LOTO`, `cavitation`) at runtime on the Speech SDK recognizer. In live testing, plain recognition turned `Gleitringdichtung` into `"glittering seal"` (`3/5` hits), while `PhraseListGrammar` lifted accuracy to `5/5` with zero training jobs or hosting fees.
- **Escalate to Custom Speech REST API v3.2 when needed:** Query `/speechtotext/v3.2/models/base` (`59` `en-US` models, `17` adaptable including base `20250808`) supporting **Language**, **Acoustic**, **AudioFiles**, **LanguageMarkdown**, **Pronunciation** (TSV), and **OutputFormatting**.
- **Cost rule for Exam AI-103:** Custom Speech *hosting endpoints* bill hourly while deployed. Only deploy custom endpoints for sustained noisy factory floors or heavy accents where runtime phrase lists fall short, and delete idle endpoints to preserve `$0.00/day` spend.

## Objective D4.7 — Direct Multimodal Audio Reasoning (`gpt-audio-mini`)
- **Why transcripts aren't enough:** Speech-to-Text strips vocal pitch, speaking rate, emotional urgency, and non-speech background audio (mechanical bearing whine, arcing, cavitation).
- **Direct `input_audio` pattern:** Base64-encode raw 24 kHz PCM WAV bytes inside a Chat Completions `input_audio` content block sent to `gpt-audio-mini` (`2025-12-15`, `GlobalStandard`) with a strict Pydantic response schema (`AudioTriageAssessment`).
- **Measured comparison (`urgent_cavitation_alert.wav`, `15.2x` `1.65–4 kHz` spectral spike):**
  - **Routine baseline (`routine_check.wav`, `HF 0.0293`):** `CALM / LOW`, `anomaly=None`.
  - **Text-Only bottleneck (STT -> `gpt-4.1-mini`, `6,858 ms`):** `ELEVATED / HIGH`, `anomaly="Not observable (text-only)"`, `cues=0`.
  - **Direct Raw Audio (`gpt-audio-mini`, `2,051 ms`):** `URGENT / CRITICAL`, `anomaly="grinding noise, mechanical bearing anomaly"`, `cues=["grinding noise", "metal-on-metal sound"]`.

## Five Key Terms to Remember
1. **Voice Live API:** Microsoft Foundry's full-duplex WebSocket uniting speech recognition, realtime reasoning, neural speech output, noise suppression, echo cancellation, and live barge-in.
2. **Semantic VAD (`azure_semantic_vad`):** Server-side turn detection that recognizes natural conversational endings and powers `interrupt_response` barge-in.
3. **`PhraseListGrammar`:** Zero-cost runtime vocabulary boosting for specialized product codes, acronyms, and industrial jargon without training a custom model.
4. **Custom Speech Adaptation:** Domain training (Acoustic, Language, and Pronunciation datasets on base `20250808`) for noisy environments or accents beyond runtime phrase hints.
5. **Direct Multimodal Audio Reasoning:** Sending raw WAV bytes via Chat Completions `input_audio` to `gpt-audio-mini` so the model perceives vocal urgency and background mechanical anomalies.
