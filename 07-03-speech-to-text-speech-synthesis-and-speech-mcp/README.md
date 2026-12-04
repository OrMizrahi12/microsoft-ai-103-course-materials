# Lesson 7.3 — Speech-to-Text, Speech Synthesis & Azure Speech MCP (Exam AI-103 D4.5)

This folder contains the complete, keyless Python codebase, JSON artifacts, visual dashboard, and sample WAV audio assets from **Lesson 7.3** of the **Microsoft Exam AI-103: Developing AI Apps and Agents on Azure** course.

## Exam Objective Covered
- **D4.5 — Convert speech to text and text to speech for agentic interactions**
  - Keyless Microsoft Entra ID authentication (`aad#<resource_id>#<entra_token>`) for `azure-cognitiveservices-speech` when `disableLocalAuth=true`
  - Real-Time `SpeechRecognizer` with word-level millisecond timestamps (`OutputFormat.Detailed`) and `PhraseListGrammar` domain boosting
  - Fast Transcription REST (`2025-10-15`) with speaker diarization + Batch Transcription REST v3.2 for asynchronous multi-hour Blob archives
  - Cascaded agentic pipeline (`Speech-to-Text -> gpt-4.1-mini VoiceDispatchAction -> Neural SpeechSynthesizer + SSML`)
  - Hosted Microsoft Azure Speech MCP Server (`Microsoft.Speech.McpService`, `2026-04-03-preview`, Streamable HTTP) reading private Azure Blob Storage audio via Entra ID RBAC and a 15-minute read-only User Delegation SAS

## Files Included
- `meridian_voice_dispatch.py` — End-to-end 4-stage keyless voice dispatch pipeline (Real-Time + Fast STT, `gpt-4.1-mini` structured dispatch JSON, SSML neural speech synthesis, Blob RBAC upload + User Delegation SAS + Hosted Azure Speech MCP).
- `meridian_speech_audit.py` — Controlled Exam AI-103 D4.5 audit benchmarking all three Speech-to-Text modes (Real-Time, Fast, Batch v3.2), plain text vs SSML cadence tuning, hosted Speech MCP discovery, and the 5-row D4.5 decision matrix.
- `.env.example` — Environment template (zero API keys, zero storage account keys).
- `notes.md` — Concise Exam AI-103 Objective D4.5 study sheet, command reference, and decision matrix.
- `assets/dashboard.html` — Self-contained 4-card visual dashboard summarizing the live pipeline and audit metrics.
- `assets/voice_dispatch_manifest.json` — Recorded live output manifest from `meridian_voice_dispatch.py`.
- `assets/speech_audit.json` — Recorded live output from `meridian_speech_audit.py`.
- `assets/field_radio_call.wav` — Two-speaker 16 kHz mono PCM WAV sample (`28.48s`).
- `assets/dispatch_alert.wav` — SSML-tuned 16 kHz mono PCM dispatch alert WAV (`13.42s`).

## Quick Start
1. Copy `.env.example` to `.env` and populate your Microsoft Foundry custom subdomain endpoint, Foundry resource ID, model deployment name (`gpt-4.1-mini`), and Azure Blob Storage account name.
2. Sign in with Azure CLI (`az login`) using an identity granted **Cognitive Services Speech User**, **Cognitive Services OpenAI User**, and **Storage Blob Data Contributor** (plus **Storage Blob Delegator** for User Delegation SAS).
3. Install dependencies:
   ```bash
   uv pip install azure-cognitiveservices-speech azure-storage-blob azure-identity openai pydantic httpx mcp python-dotenv
   ```
4. Run the 4-stage voice dispatch pipeline and D4.5 speech audit:
   ```bash
   uv run python meridian_voice_dispatch.py
   uv run python meridian_speech_audit.py
   ```
5. Open `assets/dashboard.html` in a browser to inspect the 4-card Speech-to-Text, SSML, and Speech MCP summary dashboard.
