# Lesson 7.4 — Speech as an Agent Modality: Voice Live API, Custom Speech & Audio Multimodal Reasoning

**Course:** Microsoft Exam AI-103: Developing AI Apps and Agents on Azure  
**Exam Objectives (Domain 4 — Speech & Audio Modalities):**  
- **D4.6** — Integrate speech as an agent modality using **Microsoft Foundry Voice Live API** (full-duplex WebSocket `/voice-live/realtime`, keyless Entra ID `https://ai.azure.com/.default`, `azure_semantic_vad`, `azure_deep_noise_suppression`, `server_echo_cancellation`, `interrupt_response: true`, live barge-in `response.cancel`, neural voice `en-US-Ava:DragonHDLatestNeural`) and **Custom Speech** (Speech-to-Text REST API v3.2 base model catalog, acoustic/language/pronunciation adaptation workflow, zero-training `PhraseListGrammar`, and `$0.00/day` idle endpoint governance)  
- **D4.7** — Enable **multimodal reasoning from audio inputs** by passing raw 24 kHz PCM WAV recordings via Chat Completions `input_audio` to pay-per-use `gpt-audio-mini` (`GlobalStandard`) so models detect vocal urgency and mechanical anomalies discarded by text-only transcription bottlenecks

## What You Will Build

A complete, keyless four-stage Voice Live, Custom Speech, and direct multimodal audio reasoning pipeline (`meridian_voice_live_and_audio.py`) plus a live governance audit (`meridian_audio_modality_audit.py`) running on a shared Microsoft Foundry `AIServices S0` resource via Microsoft Entra ID (`DefaultAzureCredential`, `disableLocalAuth=true`, zero API keys, `$0.00/day` idle):

1. **Stage 1 — Voice Live Full-Duplex WebSocket & Live Barge-In (D4.6):** Connects keylessly to `gpt-realtime-mini` over `/voice-live/realtime` (`api-version=2025-10-01`) with 24 kHz PCM16 audio in both directions, `azure_semantic_vad`, `azure_deep_noise_suppression`, and `server_echo_cancellation`. Delivers first spoken audio byte (`TTFAB`) in `399 ms` (`31.0x` faster than the `12,369 ms` Lesson 7.3 cascaded baseline) and executes a live barge-in via `response.cancel` + `input_audio_buffer.clear` acknowledged in `142 ms`.
2. **Stage 2 — Custom Speech REST v3.2 & `PhraseListGrammar` Benchmark (D4.6):** Audits all `59` live `en-US` Speech-to-Text v3.2 base models (`17` adaptable, base `20250808`), confirms `0` paid hosting endpoints (`$0.00/day` idle), writes clean language and pronunciation adaptation assets, and benchmarks plain recognition (`3/5` jargon hits, `"glittering seal"`) against zero-cost runtime `PhraseListGrammar` (`5/5` hits, `"Gleitringdichtung"`).
3. **Stage 3 — Direct Multimodal Audio Reasoning (D4.7):** Mixes a modulated `1850 Hz + 3700 Hz` bearing whine (`15.2x` energy above `1650 Hz`) onto an urgent seal-housing report, then compares a cascaded text-only Speech-to-Text -> `gpt-4.1-mini` path (`risk=HIGH`, `anomaly=Not observable`, `cues=0`) against raw WAV `input_audio` reasoning on `gpt-audio-mini` (`2,051 ms`, `urgency=URGENT`, `risk=CRITICAL`, catching `"grinding noise"` and `"mechanical bearing anomaly"`).
4. **Stage 4 — Live Audio Modality Audit & Visual Dashboard:** Verifies `disableLocalAuth=True`, zero paid Custom Speech endpoints, a fresh Voice Live WebSocket handshake, spectral energy ratios, and renders a 4-card dark visual dashboard (`assets/dashboard.html`) with live waveforms and the 5-row Exam AI-103 D4.6–D4.7 decision matrix.

## Files Included

- [`meridian_voice_live_and_audio.py`](meridian_voice_live_and_audio.py) — Complete keyless 4-stage pipeline for Voice Live WebSocket + barge-in, Custom Speech REST v3.2 + `PhraseListGrammar`, and direct raw WAV `input_audio` reasoning on `gpt-audio-mini`.
- [`meridian_audio_modality_audit.py`](meridian_audio_modality_audit.py) — Live Azure audit confirming `disableLocalAuth`, zero paid Custom Speech endpoints, Voice Live handshake latency, spectral energy ratios, and the D4.6–D4.7 decision matrix.
- [`.env.example`](.env.example) — Keyless Microsoft Entra ID environment template (zero API keys).
- [`assets/dashboard.html`](assets/dashboard.html) — Self-contained 4-card visual dashboard with latency bars, Custom Speech KPIs, real SVG audio waveforms, and the D4.6–D4.7 decision matrix.
- [`assets/voice_live_audio_manifest.json`](assets/voice_live_audio_manifest.json) — Reference JSON manifest from a live verified 4-stage run (`43.2s`, `$0.00/day`).
- [`assets/audio_modality_audit.json`](assets/audio_modality_audit.json) — Reference JSON report from the live Audio Modality Audit (`9.3s`, `PASS`).
- [`assets/routine_check.wav`](assets/routine_check.wav) — Baseline calm 24 kHz PCM WAV inspection clip (`HF 0.0293`).
- [`assets/urgent_cavitation_alert.wav`](assets/urgent_cavitation_alert.wav) — Urgent 24 kHz PCM WAV clip with modulated `1850 Hz + 3700 Hz` bearing whine (`HF 0.4458`, `15.2x`).
- [`assets/voicelive_response.wav`](assets/voicelive_response.wav) — Recorded full-duplex neural voice response from the live Voice Live session (`en-US-Ava:DragonHDLatestNeural`).
- [`assets/custom_speech_jargon_dataset.txt`](assets/custom_speech_jargon_dataset.txt) — Sample Custom Speech language adaptation text corpus for industrial plant terminology.
- [`assets/custom_speech_pronunciation.tsv`](assets/custom_speech_pronunciation.tsv) — Sample Custom Speech pronunciation adaptation mapping (`TSV`).
- [`notes.md`](notes.md) — Concise Exam AI-103 Objectives D4.6 & D4.7 study guide, decision matrix, and key terms.

## Quick Start

1. Copy `.env.example` to `.env` and set `FOUNDRY_RESOURCE_NAME`, `FOUNDRY_RESOURCE_ID`, `AZURE_RESOURCE_GROUP`, `FOUNDRY_MINI_DEPLOYMENT` (`gpt-4.1-mini`), and `FOUNDRY_AUDIO_DEPLOYMENT` (`gpt-audio-mini`).
2. Sign in with Azure CLI (`az login`) using Microsoft Entra ID RBAC (`Cognitive Services User` + `Cognitive Services OpenAI User`) on your Foundry `AIServices` resource.
3. Install dependencies:
   ```bash
   uv pip install aiohttp azure-cognitiveservices-speech openai httpx numpy azure-identity pydantic python-dotenv
   ```
4. Place both scripts under `apps/` and run the live pipeline and audit:
   ```bash
   uv run python apps/meridian_voice_live_and_audio.py
   uv run python apps/meridian_audio_modality_audit.py
   ```
5. Open `assets/dashboard.html` in your browser to explore the latency comparison, Custom Speech adaptation metrics, SVG waveforms, and decision matrix.

## Exam AI-103 D4.6–D4.7 Decision Matrix

| Exam Scenario | Recommended Azure Capability | Measured Proof |
|---|---|---|
| Hands-free voice agent with sub-second turns & barge-in | **Voice Live API** (WebSocket + `azure_semantic_vad` + DNS/AEC) | `399 ms` TTFAB (`31.0x` vs cascaded), `142 ms` barge-in cancel |
| Audit-logged / deterministic pipeline or strict SSML pacing | **Cascaded** Speech-to-Text -> Agent -> SSML Speech Synthesis | Inspectable text transcripts + exact SSML prosody control |
| Instant domain jargon boost at zero training/hosting cost | **`PhraseListGrammar`** (runtime hints on Speech SDK) | `3/5` (`glittering seal`) -> `5/5` (`Gleitringdichtung`), `$0/hr` |
| Noisy factory floors, heavy accents, or specialized acoustics | **Custom Speech** (Acoustic + Language + Pronunciation on base `20250808`) | `59` `en-US` models (`17` adaptable); deploy endpoints only when needed |
| Detecting vocal stress, urgency, or background mechanical faults | **Direct Audio Reasoning** (`gpt-audio-mini` `input_audio` raw WAV) | Catches `15.2x` HF bearing whine -> `CRITICAL` (`2,051 ms`) |
