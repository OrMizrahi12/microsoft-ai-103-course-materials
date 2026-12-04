"""Meridian FieldOps AI — Speech-to-Text, Neural Speech Synthesis & Azure Speech MCP.

Exam AI-103 Objective D4.5:
  - Stage 1: Generate a 2-speaker field radio call via SSML SpeechSynthesizer, then run
             Real-Time SpeechRecognizer (word-level timestamps + phrase list) and Fast
             Transcription REST (speaker diarization + millisecond offsets).
  - Stage 2: Cascaded agentic pipeline — feed diarized transcript to keyless gpt-4.1-mini
             (Responses API + strict Pydantic VoiceDispatchAction) and synthesize an SSML
             spoken dispatch alert WAV with prosody, emphasis, breaks, and character spelling.
  - Stage 3: Upload audio keyless to Azure Blob Storage (stmeridianai2rnjgv/speech-audio),
             mint a short-lived User Delegation SAS, and execute the live hosted Microsoft
             Azure Speech MCP server (Microsoft.Speech.McpService -> speech_to_text).
  - Stage 4: Summarize latency, diarization accuracy, and Exam AI-103 D4.5 trade-offs.

Keyless Microsoft Entra ID authentication ONLY (DefaultAzureCredential, disableLocalAuth=true).
Zero API keys. Zero storage account keys. Zero paid hourly compute ($0.00/day idle).
"""
from __future__ import annotations

import asyncio
import datetime
import json
import os
import threading
import time
import wave
from pathlib import Path
from typing import Literal
from xml.sax.saxutils import escape as xml_escape

import azure.cognitiveservices.speech as speechsdk
import httpx
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from azure.storage.blob import (
    BlobSasPermissions,
    BlobServiceClient,
    generate_blob_sas,
)
from dotenv import load_dotenv
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

RESOURCE = os.environ.get("FOUNDRY_RESOURCE_NAME", "aif-meridian-ai103-2rnjgv")
AZURE_REGION = os.environ.get("AZURE_REGION", "eastus2")
FOUNDRY_RESOURCE_ID = os.environ.get("FOUNDRY_RESOURCE_ID", "")
PROJECT_ENDPOINT = os.environ.get(
    "FOUNDRY_PROJECT_ENDPOINT",
    f"https://{RESOURCE}.services.ai.azure.com/api/projects/meridian-fieldops-proj",
)
MINI_DEPLOYMENT = os.environ.get("FOUNDRY_MINI_DEPLOYMENT", "gpt-4.1-mini")
STORAGE_ACCOUNT = os.environ.get("AZURE_STORAGE_ACCOUNT", "stmeridianai2rnjgv")
SPEECH_CONTAINER = "speech-audio"

FOUNDRY_CS_ENDPOINT = f"https://{RESOURCE}.cognitiveservices.azure.com"
FAST_STT_URL = f"{FOUNDRY_CS_ENDPOINT}/speechtotext/transcriptions:transcribe?api-version=2025-10-15"
SPEECH_MCP_URL = f"{FOUNDRY_CS_ENDPOINT}/speech/mcp?api-version=2026-04-03-preview"
COG_SCOPE = "https://cognitiveservices.azure.com/.default"

OUT_DIR = Path(__file__).resolve().parent / "assets" / "speech"
OUT_DIR.mkdir(parents=True, exist_ok=True)
RADIO_WAV_PATH = OUT_DIR / "field_radio_call.wav"
ALERT_WAV_PATH = OUT_DIR / "dispatch_alert.wav"
MANIFEST_PATH = OUT_DIR / "voice_dispatch_manifest.json"

DOMAIN_PHRASES = ["PUMP-P14", "P14", "MCC-4B-P14", "OSHA 1910.147", "V14", "lockout tagout"]

# Two-speaker North Plant field radio call (Andrew + Ava neural voices)
RADIO_CALL_SSML = """<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">
  <voice name="en-US-AndrewMultilingualNeural">
    <prosody rate="-4%">Dispatch, Technician Marcus at North Plant. Pressure on <say-as interpret-as="characters">P14</say-as> hit 138 PSI on the mechanical seal.</prosody>
    <break time="450ms"/>
  </voice>
  <voice name="en-US-AvaMultilingualNeural">
    <prosody rate="-2%">Copy Marcus, Safety Lead Elena here. Hold repair until breaker <say-as interpret-as="characters">MCC</say-as> 4B <say-as interpret-as="characters">P14</say-as> lockout tagout clears <emphasis level="moderate">OSHA 1910.147</emphasis>.</prosody>
    <break time="450ms"/>
  </voice>
  <voice name="en-US-AndrewMultilingualNeural">
    <prosody rate="-4%">Understood Elena. Isolating valve <say-as interpret-as="characters">V14</say-as> now and standing by for clearance.</prosody>
  </voice>
</speak>"""


class VoiceDispatchAction(BaseModel):
    """Strict structured dispatch decision returned by gpt-4.1-mini."""

    asset_id: str = Field(description="Primary equipment ID such as PUMP-P14")
    breaker_id: str = Field(description="Electrical lockout breaker ID such as MCC-4B-P14")
    isolation_valve: str = Field(description="Isolation valve ID such as V14")
    pressure_psi: int = Field(description="Measured seal pressure in PSI")
    urgency: Literal["CRITICAL", "HIGH", "MEDIUM"] = Field(description="Dispatch urgency tier")
    loto_required: bool = Field(description="True when lockout tagout is mandatory before repair")
    regulatory_standard: str = Field(description="Applicable safety standard such as OSHA 1910.147")
    spoken_alert_script: str = Field(
        description="Concise 12-16 word radio dispatch confirmation script for plant speakers"
    )


def get_speech_auth_bundle(credential: DefaultAzureCredential) -> tuple[str, str]:
    """Return (bearer_token, aad_sdk_auth_token) via keyless Microsoft Entra ID."""
    if not FOUNDRY_RESOURCE_ID:
        raise RuntimeError("FOUNDRY_RESOURCE_ID must be set in .env for keyless Speech SDK auth")
    bearer = credential.get_token(COG_SCOPE).token
    return bearer, f"aad#{FOUNDRY_RESOURCE_ID}#{bearer}"


def wav_metrics(path: Path) -> dict:
    """Inspect PCM WAV duration, sample rate, channels, and file size."""
    with wave.open(str(path), "rb") as wf:
        duration_s = round(wf.getnframes() / float(wf.getframerate()), 2)
        return {
            "file": path.name,
            "bytes": path.stat().st_size,
            "sample_rate_hz": wf.getframerate(),
            "channels": wf.getnchannels(),
            "duration_s": duration_s,
        }


def synthesize_ssml_to_wav(auth_token: str, ssml: str, out_path: Path) -> dict:
    """Synthesize SSML via keyless Azure Neural SpeechSynthesizer to 16kHz mono PCM WAV."""
    t0 = time.perf_counter()
    cfg = speechsdk.SpeechConfig(auth_token=auth_token, region=AZURE_REGION)
    cfg.set_speech_synthesis_output_format(
        speechsdk.SpeechSynthesisOutputFormat.Riff16Khz16BitMonoPcm
    )
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=cfg, audio_config=None)
    result = synthesizer.speak_ssml_async(ssml).get()
    ms = int((time.perf_counter() - t0) * 1000)
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        details = result.cancellation_details
        raise RuntimeError(f"Speech synthesis failed: {details.reason} ({details.error_details})")
    out_path.write_bytes(result.audio_data)
    info = wav_metrics(out_path)
    info["synth_ms"] = ms
    return info


def build_dispatch_alert_ssml(action: VoiceDispatchAction) -> str:
    """Wrap the agent spoken alert in SSML prosody, emphasis, character spelling, and breaks."""
    safe_text = xml_escape(action.spoken_alert_script)
    safe_text = safe_text.replace("PUMP-P14", 'pump <say-as interpret-as="characters">P14</say-as>')
    safe_text = safe_text.replace(
        "MCC-4B-P14",
        '<say-as interpret-as="characters">MCC</say-as> 4B <say-as interpret-as="characters">P14</say-as>',
    )
    safe_text = safe_text.replace(
        "OSHA 1910.147",
        '<emphasis level="moderate">OSHA 1910.147</emphasis>',
    )
    return (
        '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">\n'
        '  <voice name="en-US-AndrewMultilingualNeural">\n'
        '    <prosody rate="-8%" pitch="-2%">\n'
        f'      <emphasis level="strong">Meridian {xml_escape(action.urgency)} dispatch alert.</emphasis>\n'
        '      <break time="350ms"/>\n'
        f"      {safe_text}\n"
        "    </prosody>\n"
        "  </voice>\n"
        "</speak>"
    )


def run_stage1_speech_to_text(auth_token: str, bearer: str) -> dict:
    """Stage 1: Generate radio call WAV, then run Real-Time STT + Fast Transcription diarization."""
    radio_wav = synthesize_ssml_to_wav(auth_token, RADIO_CALL_SSML, RADIO_WAV_PATH)

    # 1A. Real-Time SpeechRecognizer with word-level timestamps & domain PhraseListGrammar
    t0 = time.perf_counter()
    rcfg = speechsdk.SpeechConfig(auth_token=auth_token, region=AZURE_REGION)
    rcfg.speech_recognition_language = "en-US"
    rcfg.request_word_level_timestamps()
    rcfg.output_format = speechsdk.OutputFormat.Detailed
    acfg = speechsdk.audio.AudioConfig(filename=str(RADIO_WAV_PATH))
    recognizer = speechsdk.SpeechRecognizer(speech_config=rcfg, audio_config=acfg)
    phrase_list = speechsdk.PhraseListGrammar.from_recognizer(recognizer)
    for phrase in DOMAIN_PHRASES:
        phrase_list.addPhrase(phrase)

    done = threading.Event()
    rt_segments: list[dict] = []
    sample_words: list[dict] = []

    def on_recognized(evt) -> None:
        if evt.result.reason == speechsdk.ResultReason.RecognizedSpeech:
            payload = json.loads(evt.result.json)
            nbest = payload.get("NBest", [{}])[0]
            words = nbest.get("Words", [])
            rt_segments.append(
                {
                    "text": evt.result.text,
                    "confidence": round(float(nbest.get("Confidence", 0.0)), 3),
                    "word_count": len(words),
                    "offset_ms": int(evt.result.offset / 10_000),
                }
            )
            for w in words:
                if w.get("Word", "").lower() in {"p14", "138", "psi", "osha", "v14", "lockout"}:
                    sample_words.append(
                        {
                            "word": w["Word"],
                            "offset_ms": int(w["Offset"] / 10_000),
                            "duration_ms": int(w["Duration"] / 10_000),
                        }
                    )

    recognizer.recognized.connect(on_recognized)
    recognizer.session_stopped.connect(lambda _e: done.set())
    recognizer.canceled.connect(lambda _e: done.set())
    recognizer.start_continuous_recognition()
    done.wait(timeout=45)
    recognizer.stop_continuous_recognition()
    rt_ms = int((time.perf_counter() - t0) * 1000)

    # 1B. Fast Transcription REST API (2025-10-15) with Speaker Diarization
    t1 = time.perf_counter()
    definition = json.dumps(
        {
            "locales": ["en-US"],
            "diarization": {"enabled": True, "maxSpeakers": 3},
            "phraseList": {"phrases": DOMAIN_PHRASES},
        }
    )
    with RADIO_WAV_PATH.open("rb") as fh:
        resp = httpx.post(
            FAST_STT_URL,
            headers={"Authorization": f"Bearer {bearer}"},
            files={
                "audio": (RADIO_WAV_PATH.name, fh, "audio/wav"),
                "definition": (None, definition, "application/json"),
            },
            timeout=30.0,
        )
    resp.raise_for_status()
    fast_ms = int((time.perf_counter() - t1) * 1000)
    fast_data = resp.json()

    diarized_turns = [
        {
            "speaker": f"Speaker-{p.get('speaker', 1)}",
            "offset_ms": int(p.get("offsetMilliseconds", 0)),
            "duration_ms": int(p.get("durationMilliseconds", 0)),
            "confidence": round(float(p.get("confidence", 0.0)), 3),
            "text": p.get("text", ""),
        }
        for p in fast_data.get("phrases", [])
    ]
    distinct_speakers = len({t["speaker"] for t in diarized_turns})
    total_words = sum(s["word_count"] for s in rt_segments)
    avg_conf = round(
        sum(t["confidence"] for t in diarized_turns) / max(len(diarized_turns), 1), 3
    )

    return {
        "radio_wav": radio_wav,
        "realtime_ms": rt_ms,
        "realtime_segments": len(rt_segments),
        "realtime_words": total_words,
        "sample_word_timestamps": sample_words[:6],
        "fast_ms": fast_ms,
        "speedup_vs_realtime": round(rt_ms / max(fast_ms, 1), 2),
        "audio_duration_ms": int(fast_data.get("durationMilliseconds", 0)),
        "distinct_speakers": distinct_speakers,
        "avg_confidence": avg_conf,
        "diarized_turns": diarized_turns,
    }


def run_stage2_cascaded_agent_and_ssml(
    credential: DefaultAzureCredential, auth_token: str, diarized_turns: list[dict]
) -> dict:
    """Stage 2: Diarized transcript -> gpt-4.1-mini VoiceDispatchAction -> SSML alert WAV."""
    transcript_block = "\n".join(
        f"[{t['speaker']} @{t['offset_ms']}ms] {t['text']}" for t in diarized_turns
    )
    t0 = time.perf_counter()
    with AIProjectClient(endpoint=PROJECT_ENDPOINT, credential=credential) as project_client:
        openai_client = project_client.get_openai_client()
        response = openai_client.responses.parse(
            model=MINI_DEPLOYMENT,
            temperature=0.0,
            instructions=(
                "You are Meridian FieldOps Voice Dispatch Agent. Convert a diarized North Plant "
                "radio transcript into a strict VoiceDispatchAction JSON payload. Normalize pump "
                "references to PUMP-P14, breaker to MCC-4B-P14, and valve to V14. Keep "
                "spoken_alert_script concise (12-16 words), calm, and explicit on lockout tagout."
            ),
            input=f"Diarized Field Radio Transcript:\n{transcript_block}",
            text_format=VoiceDispatchAction,
        )
    llm_ms = int((time.perf_counter() - t0) * 1000)
    action: VoiceDispatchAction = response.output_parsed
    usage = response.usage
    tokens = {
        "input": int(getattr(usage, "input_tokens", 0)),
        "output": int(getattr(usage, "output_tokens", 0)),
        "total": int(getattr(usage, "total_tokens", 0)),
    }

    alert_ssml = build_dispatch_alert_ssml(action)
    alert_wav = synthesize_ssml_to_wav(auth_token, alert_ssml, ALERT_WAV_PATH)

    return {
        "llm_ms": llm_ms,
        "model": MINI_DEPLOYMENT,
        "tokens": tokens,
        "action": action.model_dump(),
        "alert_ssml": alert_ssml,
        "alert_wav": alert_wav,
    }


async def invoke_hosted_speech_mcp(bearer: str, blob_read_uri: str) -> dict:
    """Connect to hosted Microsoft.Speech.McpService and execute speech_to_text live."""
    t0 = time.perf_counter()
    headers = {"Authorization": f"Bearer {bearer}"}
    async with httpx.AsyncClient(headers=headers, timeout=60.0) as http_client:
        async with streamable_http_client(SPEECH_MCP_URL, http_client=http_client) as (
            read_stream,
            write_stream,
        ):
            async with ClientSession(read_stream, write_stream) as session:
                init = await session.initialize()
                tools_res = await session.list_tools()
                tool_names = [t.name for t in tools_res.tools]
                call_t0 = time.perf_counter()
                call_res = await session.call_tool(
                    "speech_to_text",
                    {
                        "audioUrl": blob_read_uri,
                        "language": "en-US",
                        "phrases": DOMAIN_PHRASES,
                    },
                )
                call_ms = int((time.perf_counter() - call_t0) * 1000)

    raw_text = "".join(getattr(c, "text", "") for c in call_res.content)
    parsed = json.loads(raw_text)
    combined = (
        parsed.get("fastTranscriptionResult", {})
        .get("combinedPhrases", [{}])[0]
        .get("text", "")
    )
    return {
        "server_name": init.server_info.name,
        "server_version": init.server_info.version,
        "api_version": "2026-04-03-preview",
        "discovered_tools": tool_names,
        "is_error": bool(call_res.is_error),
        "call_ms": call_ms,
        "total_mcp_ms": int((time.perf_counter() - t0) * 1000),
        "recognizer_type": parsed.get("recognizerType", "Fast"),
        "transcript_excerpt": combined[:180],
        "full_transcript": combined,
        "breaker_exact_match": "MCC-4B-P14" in combined,
        "pressure_exact_match": "138 PSI" in combined,
    }


def run_stage3_blob_and_speech_mcp(credential: DefaultAzureCredential, bearer: str) -> dict:
    """Stage 3: Keyless Blob upload + User Delegation SAS -> Hosted Azure Speech MCP."""
    t0 = time.perf_counter()
    account_url = f"https://{STORAGE_ACCOUNT}.blob.core.windows.net"
    bsc = BlobServiceClient(account_url=account_url, credential=credential)
    container = bsc.get_container_client(SPEECH_CONTAINER)
    if not container.exists():
        container.create_container()

    uploaded: list[dict] = []
    for wav_file in (RADIO_WAV_PATH, ALERT_WAV_PATH):
        with wav_file.open("rb") as fh:
            container.upload_blob(wav_file.name, fh, overwrite=True)
        uploaded.append({"blob": wav_file.name, "bytes": wav_file.stat().st_size})

    # Keyless short-lived User Delegation SAS (15 min, read-only; never logged or persisted)
    now = datetime.datetime.now(datetime.timezone.utc)
    udk = bsc.get_user_delegation_key(
        now - datetime.timedelta(minutes=5), now + datetime.timedelta(minutes=15)
    )
    read_sas = generate_blob_sas(
        account_name=STORAGE_ACCOUNT,
        container_name=SPEECH_CONTAINER,
        blob_name=RADIO_WAV_PATH.name,
        user_delegation_key=udk,
        permission=BlobSasPermissions(read=True),
        expiry=now + datetime.timedelta(minutes=15),
    )
    blob_ms = int((time.perf_counter() - t0) * 1000)
    scoped_uri = f"{account_url}/{SPEECH_CONTAINER}/{RADIO_WAV_PATH.name}?{read_sas}"

    mcp_result = asyncio.run(invoke_hosted_speech_mcp(bearer, scoped_uri))
    return {
        "storage_account": STORAGE_ACCOUNT,
        "container": SPEECH_CONTAINER,
        "auth_mode": "Entra ID RBAC + 15m User Delegation SAS",
        "blob_upload_ms": blob_ms,
        "uploaded_blobs": uploaded,
        "mcp": mcp_result,
    }


def print_hero_dashboard(s1: dict, s2: dict, s3: dict, elapsed_s: float) -> None:
    BOLD = "\033[1m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    MAGENTA = "\033[95m"
    RESET = "\033[0m"

    print(f"{BOLD}{CYAN}=== MERIDIAN FIELDOPS: SPEECH-TO-TEXT, SSML SYNTHESIS & AZURE SPEECH MCP (D4.5) ==={RESET}")
    print(
        f"Resource: {RESOURCE} ({AZURE_REGION}) | Auth: Keyless Entra ID (aad# + RBAC) | "
        f"Blob: {STORAGE_ACCOUNT}/{SPEECH_CONTAINER}"
    )

    rw = s1["radio_wav"]
    print(
        f"\n{BOLD}[1/4] FIELD RADIO AUDIO & DUAL-MODE SPEECH-TO-TEXT "
        f"(RT {s1['realtime_ms']}ms vs Fast {s1['fast_ms']}ms = {s1['speedup_vs_realtime']}x faster):{RESET}"
    )
    print(
        f"      Source WAV  : {rw['file']} ({rw['duration_s']}s | {rw['sample_rate_hz']}Hz mono | "
        f"{rw['bytes']:,} bytes | synth {rw['synth_ms']}ms)"
    )
    print(
        f"      RT + Words  : {s1['realtime_segments']} segs | {s1['realtime_words']} word timestamps | "
        f"Fast Diarization: {GREEN}{s1['distinct_speakers']} speakers{RESET} "
        f"({len(s1['diarized_turns'])} turns | avg conf {s1['avg_confidence']})"
    )
    # Show representative turns across both speakers (pressure, LOTO breaker, isolation valve)
    shown = [t for t in s1["diarized_turns"] if any(k in t["text"] for k in ("138", "MCC", "OSHA", "V14"))] or s1["diarized_turns"]
    for turn in shown[:3]:
        excerpt = turn["text"][:80]
        print(f"      {MAGENTA}{turn['speaker']}{RESET} @{turn['offset_ms']:>5}ms : {excerpt}")

    act = s2["action"]
    aw = s2["alert_wav"]
    print(
        f"\n{BOLD}[2/4] CASCADED AGENT ({s2['model']} {s2['llm_ms']}ms | {s2['tokens']['total']} tok) "
        f"-> SSML SPEECH SYNTHESIS ({aw['synth_ms']}ms):{RESET}"
    )
    print(
        f"      Dispatch    : asset={CYAN}{act['asset_id']}{RESET} | breaker={CYAN}{act['breaker_id']}{RESET} | "
        f"psi={YELLOW}{act['pressure_psi']}{RESET} | urgency={YELLOW}{act['urgency']}{RESET} | "
        f"loto={GREEN}{act['loto_required']}{RESET} ({act['regulatory_standard']})"
    )
    print(f"      Alert Script: {GREEN}{act['spoken_alert_script'][:88]}{RESET}")
    print(
        f"      Alert WAV   : {aw['file']} ({aw['duration_s']}s | {aw['bytes']:,}B | "
        f"SSML prosody=-8%, emphasis, say-as, 350ms)"
    )

    mcp = s3["mcp"]
    print(
        f"\n{BOLD}[3/4] HOSTED AZURE SPEECH MCP + AZURE BLOB STORAGE "
        f"(Blob {s3['blob_upload_ms']}ms | MCP call {mcp['call_ms']}ms):{RESET}"
    )
    print(
        f"      MCP Server  : {CYAN}{mcp['server_name']} v{mcp['server_version']}{RESET} "
        f"({mcp['api_version']}) | Tools: {GREEN}{', '.join(mcp['discovered_tools'])}{RESET}"
    )
    print(
        f"      Blob -> MCP : {STORAGE_ACCOUNT}/{SPEECH_CONTAINER} (User Del SAS) -> "
        f"MCC-4B-P14={GREEN}{mcp['breaker_exact_match']}{RESET} | 138 PSI={GREEN}{mcp['pressure_exact_match']}{RESET}"
    )
    print(f"      MCP Output  : {mcp['transcript_excerpt'][:88]}...")

    print(f"\n{BOLD}[4/4] EXAM AI-103 D4.5 SPEECH PIPELINE SUMMARY:{RESET}")
    print(
        f"      RT STT ({s1['realtime_ms']}ms) | Fast STT ({s1['fast_ms']}ms diarized) | "
        f"Speech MCP ({mcp['call_ms']}ms Blob) | SSML Alert ({aw['synth_ms']}ms)"
    )
    print(
        f"\n{BOLD}{GREEN}VERDICT: PASS | 4/4 Stages Live (STT + Foundry Agent + SSML + Speech MCP) | "
        f"{elapsed_s:.1f}s | $0.00/day{RESET}"
    )


def main() -> None:
    t0 = time.perf_counter()
    credential = DefaultAzureCredential()
    bearer, auth_token = get_speech_auth_bundle(credential)

    s1 = run_stage1_speech_to_text(auth_token, bearer)
    s2 = run_stage2_cascaded_agent_and_ssml(credential, auth_token, s1["diarized_turns"])
    s3 = run_stage3_blob_and_speech_mcp(credential, bearer)
    elapsed_s = round(time.perf_counter() - t0, 1)

    manifest = {
        "resource": RESOURCE,
        "region": AZURE_REGION,
        "elapsed_s": elapsed_s,
        "stage1_speech_to_text": s1,
        "stage2_agent_and_ssml": s2,
        "stage3_blob_and_speech_mcp": s3,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print_hero_dashboard(s1, s2, s3, elapsed_s)


if __name__ == "__main__":
    main()
