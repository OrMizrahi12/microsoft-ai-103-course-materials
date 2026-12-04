# Lesson 7.3 Study Notes — Exam AI-103 Objective D4.5

## 1. Keyless Entra ID Authentication for Azure Speech
When your Microsoft Foundry (`AIServices S0`) resource enforces `disableLocalAuth=true`, API keys (`AZURE_SPEECH_KEY`) are rejected. Instead:
1. Acquire a bearer token for scope `https://cognitiveservices.azure.com/.default` via `DefaultAzureCredential`.
2. Format the Speech SDK auth token as:
   ```python
   auth_token = f"aad#{foundry_resource_id}#{entra_bearer_token}"
   speech_config = speechsdk.SpeechConfig(auth_token=auth_token, region="eastus2")
   ```
3. For Fast Transcription REST, Batch Transcription REST v3.2, and Hosted Azure Speech MCP, pass the Entra ID token directly in `Authorization: Bearer <token>`.

## 2. Speech-to-Text Modes Comparison (28.48s Field Radio WAV)
| Mode | Mechanism | Measured Live Result | Best Exam AI-103 Scenario |
|---|---|---|---|
| **Real-Time SDK** | `SpeechRecognizer` streaming + `request_word_level_timestamps()` + `OutputFormat.Detailed` + `PhraseListGrammar` | `11,886 ms` · `48` word timestamps | Live microphones, real-time captions, low-latency streaming |
| **Fast Transcription REST** | Synchronous multipart POST (`api-version=2025-10-15`) with `diarization.enabled=True` & `phraseList` | `3,313–4,578 ms` (`2.6x–3.59x` faster) · `2` speakers · `0.853` conf | Synchronous recorded files `<= 2 hours` needing fast speaker diarization |
| **Batch Transcription REST v3.2** | Asynchronous job API against Azure Blob Storage containers | `HTTP 200` (`1,717 ms` probe) | Multi-hour recorded audio archives in Azure Blob Storage |

## 3. Domain Boosting & Cascaded Agent Normalization
- **`PhraseListGrammar.from_recognizer(recognizer)`** boosts rare industrial jargon (`PUMP-P14`, `MCC-4B-P14`, `OSHA 1910.147`, `V14`, `lockout tagout`) at recognition time before text reaches an LLM.
- Downstream structured extraction (`gpt-4.1-mini` via `responses.parse` + Pydantic `VoiceDispatchAction`) normalizes acoustic slips (e.g., mapping `"valve E14"` cleanly to `isolation_valve="V14"`) and enforces safety fields (`loto_required=True`, `regulatory_standard="OSHA 1910.147"`).

## 4. Neural Speech Synthesis & SSML Tuning
`SpeechSynthesizer` with `speak_ssml_async` accepts Speech Synthesis Markup Language (SSML) to control spoken clarity over noisy channels:
- `<prosody rate="-8%" pitch="-2%">` — slows pacing and lowers pitch for calm, intelligible delivery.
- `<emphasis level="strong">` — stresses critical severity phrases.
- `<say-as interpret-as="characters">P14</say-as>` — spells out equipment and breaker codes character by character.
- `<break time="350ms"/>` — inserts deliberate pauses around safety instructions.
- **Live Proof:** Plain text synthesis produced `12.62s` of audio vs `15.12s` tuned SSML (`+19.8%` calmer cadence).

## 5. Hosted Azure Speech MCP + Keyless Blob User Delegation SAS
- Endpoint: `/speech/mcp?api-version=2026-04-03-preview` via `mcp` `streamable_http_client` with Entra ID bearer header.
- Server identity verified live: `Microsoft.Speech.McpService v1.0.0.0`, exposing tool `speech_to_text`.
- **Keyless private audio flow:**
  1. Upload WAV files to Azure Blob Storage using `DefaultAzureCredential` (Entra ID RBAC, zero storage account keys).
  2. Call `BlobServiceClient.get_user_delegation_key(...)` to mint a short-lived (15-minute), read-only **User Delegation SAS** in memory (never written to disk).
  3. Pass the scoped SAS URL in `audioUrl` to `session.call_tool("speech_to_text", ...)` (`2,685 ms` live, verifying `MCC-4B-P14=True` and `138 PSI=True`).

## 6. Exam AI-103 Objective D4.5 Decision Matrix
1. **Live mic / streaming word captions** -> Real-Time `SpeechRecognizer` + `PhraseListGrammar`
2. **Fast synchronous file transcription (`<= 2 hrs`) + diarization** -> Fast Transcription REST (`2025-10-15`)
3. **Multi-hour archive audio in Blob Storage** -> Batch Transcription REST v3.2 (async Blob SAS)
4. **Spoken alerts with jargon & pacing control** -> Neural `SpeechSynthesizer` + SSML (`prosody`, `emphasis`, `say-as`, `break`)
5. **Agent-invoked dynamic audio tool discovery** -> Hosted Azure Speech MCP + User Delegation SAS
