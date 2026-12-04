# Exam AI-103 Study Notes — Lesson 7.5: Real-Time Speech Translation & Live Interpreter Workflows

## Exam Objective Covered (Section 7 / Domain 4 Finale)

- **D4.8 — Translate speech into other languages by using language models and Foundry Tools:**
  - **Azure Speech Translation Multi-Target Fan-Out (`TranslationRecognizer`):** Configure `SpeechTranslationConfig` with one source recognition language (`en-US`) and multiple `add_target_language(...)` calls (`de`, `es`, `fr`) so one audio stream produces simultaneous translations at near-constant latency (`1.01x` overhead for `3x` languages).
  - **Phrase Boosting & Speech-to-Speech Callbacks:** Attach `PhraseListGrammar.from_recognizer(recognizer)` to preserve domain safety tags (`Pump P-14`, `MCC-4B-P14`, `OSHA 1910.147`). Setting `voice_name` streams one spoken target language directly through `recognizer.synthesizing`, while a `ThreadPoolExecutor` handles additional target languages via parallel neural speech synthesis.
  - **Live Interpreter API (Universal v2 Endpoint):** Connect to `wss://<region>.stt.speech.microsoft.com/speech/universal/v2` with `PropertyId.SpeechServiceConnection_LanguageIdMode = "Continuous"` to track live mid-session language switching (`de-DE -> es-ES`) in a single audio stream, or pass an empty `AutoDetectSourceLanguageConfig()` for zero-candidate open-range detection.
  - **Keyless Speech SDK Universal v2 Rule:** Passing `auth_token` alongside `endpoint` in `SpeechTranslationConfig(...)` raises `ValueError`. Construct `SpeechTranslationConfig(endpoint=...)` first, then set `cfg.authorization_token = f"aad#{resource_id}#{token}"` on the following line when `disableLocalAuth=true`.
  - **Personal Voice Governance:** Requesting `voice_name="personal-voice"` preserves speaker timbre only on subscriptions approved through Microsoft's **Personal Voice Limited Access** program; unapproved resources return a clear `BadRequest` gate so production code falls back gracefully to a prebuilt neural voice.
  - **Direct LLM Audio Translation (`gpt-audio-mini`):** Encode raw WAV bytes as base64 inside `input_audio` to translate directly into idiomatic structured Pydantic JSON (`DirectAudioTranslationResult`) or direct spoken audio (`llm_audio_de.wav`) with natural operational register and zero intermediate transcription step.

## Live Measured Comparison (Meridian FieldOps, `eastus2`)

| Pipeline Stage / Live Test | Measured Result | Key Takeaway |
|---|---|---|
| Stage 1: Single-Stream Multi-Target Fan-Out (`en-US -> de, es, fr`) | `7,229 ms` · `7` PhraseList hints · `4/4` safety tags in all 3 langs · DE callback `493,244 B` (`15.41s`) · ES+FR parallel synth `1,562 ms` | One recognition pass produces 3 literal, safety-tag-accurate translations + streaming German S2S audio |
| Stage 2A: Live Interpreter v2 Continuous Switch (`de-DE -> es-ES`) | `9,744 ms` on `22.74s` bilingual WAV · `[de-DE -> de-DE -> es-ES]` (`@0.07s` -> `@13.61s`) · `705,332 B` EN WAV | Seamless mid-session language switching inside one continuous audio stream |
| Stage 2B & 2C: Open-Range LID & Personal Voice Probe | Open-range: `3` turns translated zero-candidate (`712,132 B`, `10,041 ms`) · Personal Voice probe: `LIMITED_ACCESS_GATED` (`1,917 ms` -> Neural fallback) | Zero-candidate detection works without pre-declaring locales; Personal Voice requires Limited Access approval |
| Stage 3: Direct LLM Audio Translation (`gpt-audio-mini`) | Idiomatic JSON: `5,208 ms` (`504` tok, `4/4` tags) · Direct German S2S WAV: `4,699 ms` (`669,644 B`, `13.95s`, `589` tok) | Adapts radio register (`"Zur Kontrolle..."`, `"Verstanden... Ende der Nachricht."`) without separate STT |
| Audit: 1-Target vs 3-Target Scaling Benchmark | `1` target (`de`): `6,103 ms` vs `3` targets (`de, es, fr`): `6,147 ms` -> **`1.01x` ratio for `3x` languages** | Server-side translation fans out in parallel after a single speech recognition pass |
| Security & Cost Posture (`aif-meridian-ai103-2rnjgv`) | `disableLocalAuth=True` · `0` paid hourly Speech/Voice endpoints · `$0.00/day` idle | Production-safe keyless Entra ID auth replacing portal starter `AZURE_SPEECH_KEY` |

## Exam AI-103 Architecture Decision Matrix (Objective D4.8)

| Approach | Core Strength | Best Fit (Exam AI-103 D4.8) |
|---|---|---|
| **Azure Speech `TranslationRecognizer`** | 1 stream -> N targets (`1.01x` scaling) | Single-pass multi-language broadcast captions + `PhraseListGrammar` + 1 built-in S2S callback voice |
| **Live Interpreter API (Universal v2)** | Open-range LID + mid-session switching | Multilingual meetings where speakers switch languages live or use approved Personal Voice |
| **`gpt-audio-mini` Direct Audio** | Idiomatic register + structured JSON / S2S | Tone/register adaptation, Pydantic JSON extraction, and downstream agent tool workflows |
| **Voice Live API + Tools** | Full-duplex barge-in | Interactive multilingual voice agents requiring sub-second turn-taking and tool calls |

## Five Key Terms to Memorize

1. **TranslationRecognizer Multi-Target Fan-Out** — Translating one speech stream into multiple target languages simultaneously at near-constant latency (`1.01x` for 3 languages).
2. **Live Interpreter Universal v2 Endpoint** — `wss://<region>.stt.speech.microsoft.com/speech/universal/v2`, powering continuous mid-session language switching and zero-candidate open-range detection.
3. **Personal Voice Preservation** — Replicating speaker timbre in Live Interpreter under Microsoft Limited Access approval, with clean neural voice fallback when gated.
4. **Direct LLM Audio Translation** — Passing raw WAV bytes via `input_audio` to `gpt-audio-mini` for idiomatic register adaptation, Pydantic JSON output, and direct spoken responses.
5. **Keyless Speech Authorization** — Constructing `SpeechTranslationConfig(endpoint=...)` first and assigning `authorization_token = "aad#<resourceId>#<token>"` on the next line when `disableLocalAuth=true`.
