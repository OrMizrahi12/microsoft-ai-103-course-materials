# Lesson 7.5 — Real-Time Speech Translation & Live Interpreter Workflows

Hands-on reference materials for **Microsoft Exam AI-103: Developing AI Apps and Agents on Azure** (Objective **D4.8** — Section 7 / Exam Domain 4 Finale).

## Included Files

- `meridian_speech_translator.py` — End-to-end 4-stage keyless Python pipeline implementing all three Exam AI-103 Objective D4.8 speech translation architectures:
  1. **Single-Stream Multi-Target Fan-Out** (`TranslationRecognizer`, `en-US -> de, es, fr`) with `PhraseListGrammar` safety-tag boosting, built-in `synthesizing` speech-to-speech callback (`de-DE-ConradNeural`), and parallel neural speech synthesis (`ThreadPoolExecutor`) for Spanish and French WAV outputs.
  2. **Microsoft Foundry Live Interpreter API** on the Universal v2 WebSocket endpoint (`wss://eastus2.stt.speech.microsoft.com/speech/universal/v2`), demonstrating continuous mid-session `de-DE -> es-ES` language switching, zero-candidate open-range `AutoDetectSourceLanguageConfig()`, and transparent `personal-voice` Limited Access gate handling with clean neural voice fallback.
  3. **Direct LLM Audio Translation** via keyless pay-per-use `gpt-audio-mini` (`input_audio` base64 WAV) producing both structured idiomatic `de`/`es`/`fr` Pydantic JSON (`DirectAudioTranslationResult`) and a direct spoken German radio WAV (`llm_audio_de.wav`) without an intermediate transcription step.
  4. **Side-by-Side Comparison Manifest** (`assets/speech_translation_manifest.json`) verifying safety-tag retention and latencies across all four stages (`47.9s` live, `VERDICT: PASS`).
- `meridian_speech_translation_audit.py` — Controlled live audit proving `disableLocalAuth=true` keyless posture, zero paid hourly endpoints (`$0.00/day` idle), single-stream 1-target (`6,103 ms`) vs 3-target (`6,147 ms`) fan-out scaling (`1.01x` ratio for `3x` languages), Live Interpreter v2 switching & Personal Voice gate behavior, and the Exam AI-103 D4.8 decision matrix (`18.8s` live, `SPEECH TRANSLATION AUDIT: PASS`).
- `.env.example` — Keyless Microsoft Entra ID environment template (`FOUNDRY_RESOURCE_NAME`, `FOUNDRY_RESOURCE_ID`, `AZURE_REGION=eastus2`, `FOUNDRY_AUDIO_DEPLOYMENT=gpt-audio-mini`). Zero API keys required.
- `assets/dashboard.html` — 4-card visual proof dashboard built from live Hero and Audit run outputs.
- `assets/speech_translation_manifest.json` & `assets/speech_translation_audit.json` — Recorded live run artifacts from the lesson demonstration.
- `assets/*.wav` — Recorded sample dispatch, bilingual switch, and translated audio clips (`en_dispatch_brief.wav`, `dispatch_de_s2s.wav`, `dispatch_es.wav`, `dispatch_fr.wav`, `turn_de_north_plant.wav`, `turn_es_safety_lead.wav`, `bilingual_de_es_switch.wav`, `live_interpreter_en.wav`, `llm_audio_de.wav`).
- `notes.md` — Exam AI-103 Objective D4.8 study guide, live benchmark table, decision matrix, and five key terms.

## Quickstart (Keyless Entra ID)

1. Install Python dependencies in your virtual environment:

   ```bash
   uv pip install "azure-cognitiveservices-speech>=1.53.0" "openai>=3.62.2" "azure-identity>=1.27.0" "pydantic>=2.14.0" python-dotenv
   ```

2. Sign in with Azure CLI and configure `.env` from `.env.example`:

   ```bash
   az login
   cp .env.example .env
   ```

   Ensure your Microsoft Entra ID identity holds **Cognitive Services Speech User** (or **Cognitive Services User**) on your Microsoft Foundry `AIServices` resource (`disableLocalAuth=true`).

3. Run the 4-stage live Speech Translation & Live Interpreter pipeline and the controlled audit:

   ```bash
   uv run python meridian_speech_translator.py
   uv run python meridian_speech_translation_audit.py
   ```

## Security & Cost Hygiene

- **Zero API keys in code:** Both Azure Speech SDK (`aad#<FOUNDRY_RESOURCE_ID>#<entra_token>`) and `AzureOpenAI` (`get_bearer_token_provider`) authenticate exclusively via `DefaultAzureCredential` with scope `https://cognitiveservices.azure.com/.default`.
- **Critical Speech SDK Universal v2 rule:** When constructing `SpeechTranslationConfig(endpoint=LIVE_INTERPRETER_V2_ENDPOINT)`, do **not** pass `auth_token` in the constructor (it raises `ValueError`); assign `v2_cfg.authorization_token = aad_token` on the next line.
- **$0.00/day idle cost:** Uses pay-per-use `AIServices` `S0` (`eastus2`) and `GlobalStandard` `gpt-audio-mini` (`2025-12-15`) with zero paid hourly endpoints provisioned.
