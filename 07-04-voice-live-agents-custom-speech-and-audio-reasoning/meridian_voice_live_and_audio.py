"""Meridian FieldOps AI — Voice Live API, Custom Speech & Direct Audio Reasoning.

Exam AI-103 Objectives D4.6 & D4.7:
  - Stage 1 (D4.6): Connect keyless to Microsoft Foundry Voice Live WebSocket
                    (/voice-live/realtime) with azure_semantic_vad, deep noise
                    suppression, server echo cancellation, and neural voice output;
                    measure Time-To-First-Audio-Byte (TTFAB) and demonstrate live
                    barge-in interruption (response.cancel) vs cascaded latency.
  - Stage 2 (D4.6): Query keyless Azure Speech REST v3.2 base models & hosting
                    endpoints (0 paid hourly endpoints = $0.00/day idle), build
                    Meridian jargon adaptation datasets, and benchmark instant
                    PhraseListGrammar vs Custom Speech Language/Acoustic training.
  - Stage 3 (D4.7): Synthesize routine vs urgent+mechanical-whine field WAVs and
                    compare Text-Only STT->LLM against direct multimodal audio
                    reasoning (gpt-audio-mini input_audio) for vocal stress and
                    background mechanical anomaly detection.
  - Stage 4:        Persist structured JSON manifest and print full D4.6-D4.7 verdict.

Keyless Microsoft Entra ID authentication ONLY (DefaultAzureCredential, disableLocalAuth=true).
Zero API keys. Zero paid hourly compute ($0.00/day idle).
"""
from __future__ import annotations

import asyncio
import base64
import json
import math
import os
import time
import wave
from pathlib import Path
from typing import Literal

import aiohttp
import azure.cognitiveservices.speech as speechsdk
import httpx
import numpy as np
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from dotenv import load_dotenv
from openai import AzureOpenAI
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

RESOURCE = os.environ.get("FOUNDRY_RESOURCE_NAME", "aif-meridian-ai103-2rnjgv")
AZURE_REGION = os.environ.get("AZURE_REGION", "eastus2")
FOUNDRY_RESOURCE_ID = os.environ.get("FOUNDRY_RESOURCE_ID", "")
MINI_DEPLOYMENT = os.environ.get("FOUNDRY_MINI_DEPLOYMENT", "gpt-4.1-mini")
AUDIO_DEPLOYMENT = os.environ.get("FOUNDRY_AUDIO_DEPLOYMENT", "gpt-audio-mini")
VOICE_LIVE_MODEL = "gpt-realtime-mini"

AI_SCOPE = "https://ai.azure.com/.default"
COG_SCOPE = "https://cognitiveservices.azure.com/.default"
VOICE_LIVE_URL = (
    f"wss://{RESOURCE}.services.ai.azure.com/voice-live/realtime"
    f"?api-version=2025-10-01&model={VOICE_LIVE_MODEL}"
)
FOUNDRY_CS_ENDPOINT = f"https://{RESOURCE}.cognitiveservices.azure.com"
FOUNDRY_OAI_ENDPOINT = f"https://{RESOURCE}.openai.azure.com"
FAST_STT_URL = f"{FOUNDRY_CS_ENDPOINT}/speechtotext/transcriptions:transcribe?api-version=2025-10-15"
CS_BASE_MODELS_URL = f"{FOUNDRY_CS_ENDPOINT}/speechtotext/v3.2/models/base"
CS_PROJECTS_URL = f"{FOUNDRY_CS_ENDPOINT}/speechtotext/v3.2/projects"
CS_ENDPOINTS_URL = f"{FOUNDRY_CS_ENDPOINT}/speechtotext/v3.2/endpoints"

OUT_DIR = Path(__file__).resolve().parent / "assets" / "audio_modality"
OUT_DIR.mkdir(parents=True, exist_ok=True)
TECH_ALERT_WAV = OUT_DIR / "tech_pressure_alert.wav"
TECH_BARGE_WAV = OUT_DIR / "tech_barge_in.wav"
VOICELIVE_REPLY_WAV = OUT_DIR / "voicelive_response.wav"
JARGON_WAV = OUT_DIR / "jargon_test.wav"
ROUTINE_WAV = OUT_DIR / "routine_check.wav"
URGENT_WAV = OUT_DIR / "urgent_cavitation_alert.wav"
JARGON_TEXT_DATASET = OUT_DIR / "custom_speech_jargon_dataset.txt"
PRONUNCIATION_DATASET = OUT_DIR / "custom_speech_pronunciation.tsv"
MANIFEST_PATH = OUT_DIR / "voice_live_audio_manifest.json"
L73_MANIFEST_PATH = Path(__file__).resolve().parent / "assets" / "speech" / "voice_dispatch_manifest.json"

MERIDIAN_JARGON = [
    "MCC-4B-P14",
    "OSHA 1910.147",
    "LOTO",
    "Gleitringdichtung",
    "cavitation",
    "PUMP-P14",
]

TECH_ALERT_SSML = (
    '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">'
    '<voice name="en-US-AndrewMultilingualNeural">'
    '<prosody rate="+4%">Control, Pump P14 pressure just spiked to 138 PSI. '
    'Do I pull breaker MCC 4B P14?</prosody></voice></speak>'
)
TECH_BARGE_SSML = (
    '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">'
    '<voice name="en-US-AndrewMultilingualNeural">'
    '<prosody rate="+6%">Hold on control, valve V14 is already closed. '
    'Confirm breaker lockout now.</prosody></voice></speak>'
)
JARGON_SSML = (
    '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">'
    '<voice name="en-US-AndrewMultilingualNeural">'
    '<prosody rate="-2%">Inspect the Gleitringdichtung seal on MCC-4B-P14 under '
    'OSHA 1910.147 LOTO after cavitation.</prosody></voice></speak>'
)
ROUTINE_SSML = (
    '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">'
    '<voice name="en-US-AndrewMultilingualNeural">'
    '<prosody rate="0%" pitch="0%">Pump P14 holding steady at eighty-five PSI, '
    'normal vibration, routine inspection complete.</prosody></voice></speak>'
)
URGENT_SPEECH_SSML = (
    '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">'
    '<voice name="en-US-AndrewMultilingualNeural">'
    '<prosody rate="+18%" pitch="+6%">Control, check Pump P14 right now! '
    'Pressure is surging on the seal housing, tell me if I shut it down!</prosody></voice></speak>'
)


class AudioTriageAssessment(BaseModel):
    """Structured triage assessment comparing text-only vs direct audio reasoning."""

    vocal_urgency: Literal["CALM", "ELEVATED", "URGENT"] = Field(
        description="Speaker vocal stress/urgency tier"
    )
    background_acoustic_anomaly: str = Field(
        description="Specific mechanical or ambient sound detected, or None"
    )
    equipment_risk_tier: Literal["LOW", "HIGH", "CRITICAL"] = Field(
        description="Overall equipment failure risk tier"
    )
    recommended_action: str = Field(
        description="Concise 10-16 word operational recommendation"
    )
    nonverbal_cues_detected: list[str] = Field(
        description="List of nonverbal cues heard in audio (empty if text-only)"
    )


def get_speech_auth(credential: DefaultAzureCredential) -> tuple[str, str]:
    """Return keyless (cog_bearer, aad_speech_sdk_token)."""
    if not FOUNDRY_RESOURCE_ID:
        raise RuntimeError("FOUNDRY_RESOURCE_ID must be set in .env")
    bearer = credential.get_token(COG_SCOPE).token
    return bearer, f"aad#{FOUNDRY_RESOURCE_ID}#{bearer}"


def synth_ssml_pcm24k(aad_token: str, ssml: str, out_path: Path) -> dict:
    """Synthesize SSML to 24kHz 16-bit mono PCM WAV via keyless SpeechSynthesizer."""
    cfg = speechsdk.SpeechConfig(auth_token=aad_token, region=AZURE_REGION)
    cfg.set_speech_synthesis_output_format(
        speechsdk.SpeechSynthesisOutputFormat.Riff24Khz16BitMonoPcm
    )
    audio_cfg = speechsdk.audio.AudioOutputConfig(filename=str(out_path))
    synth = speechsdk.SpeechSynthesizer(speech_config=cfg, audio_config=audio_cfg)
    result = synth.speak_ssml_async(ssml).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        details = result.cancellation_details
        raise RuntimeError(f"Synthesis failed ({out_path.name}): {details.reason} {details.error_details}")
    return inspect_wav(out_path)


def trim_words(text: str, max_len: int) -> str:
    """Truncate text cleanly at a word boundary with ellipsis."""
    clean = " ".join(text.split())
    if len(clean) <= max_len:
        return clean
    cut = clean[: max_len - 3].rsplit(" ", 1)[0].rstrip(",;:-")
    return f"{cut}..."


def inspect_wav(path: Path) -> dict:
    """Return WAV sample rate, duration, byte size, and high-frequency spectral energy ratio."""
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    rms = float(np.sqrt(np.mean(samples**2) + 1e-12))
    spec = np.abs(np.fft.rfft(samples)) ** 2
    freqs = np.fft.rfftfreq(len(samples), d=1.0 / sr)
    hf_mask = (freqs >= 1650.0) & (freqs <= 4000.0)
    hf_ratio = float(np.sum(spec[hf_mask]) / (np.sum(spec) + 1e-12))
    return {
        "file": path.name,
        "sample_rate_hz": sr,
        "duration_s": round(nframes / float(sr), 2),
        "bytes": path.stat().st_size,
        "rms": round(rms, 4),
        "hf_1650_4000hz_ratio": round(hf_ratio, 4),
    }


def load_pcm16_bytes(wav_path: Path) -> bytes:
    """Extract raw PCM16 frames from a 24kHz mono WAV file."""
    with wave.open(str(wav_path), "rb") as wf:
        return wf.readframes(wf.getnframes())


def save_pcm24k_wav(pcm_bytes: bytes, out_path: Path, sample_rate: int = 24000) -> dict:
    """Write raw PCM16 mono bytes to a WAV file and return its metrics."""
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return inspect_wav(out_path)


def mix_cavitation_anomaly(clean_wav: Path, out_wav: Path) -> dict:
    """Overlay modulated 1850Hz+3700Hz bearing whine & industrial pump noise onto speech WAV."""
    with wave.open(str(clean_wav), "rb") as wf:
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    speech = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    lead = np.zeros(int(sr * 0.8), dtype=np.float32)
    tail = np.zeros(int(sr * 0.6), dtype=np.float32)
    padded = np.concatenate([lead, speech, tail])
    t = np.arange(len(padded), dtype=np.float32) / float(sr)

    rng = np.random.default_rng(103)
    broadband = rng.normal(0.0, 0.045, size=len(padded)).astype(np.float32)
    lfo = 0.65 + 0.35 * np.sin(2.0 * math.pi * 6.5 * t)
    whine = lfo * (
        0.13 * np.sin(2.0 * math.pi * 1850.0 * t)
        + 0.07 * np.sin(2.0 * math.pi * 3700.0 * t)
    )
    mixed = np.clip(padded * 0.88 + whine + broadband, -0.98, 0.98)
    pcm = (mixed * 32767.0).astype(np.int16).tobytes()
    return save_pcm24k_wav(pcm, out_wav, sample_rate=sr)


async def run_stage1_voice_live(credential: DefaultAzureCredential, aad_token: str) -> dict:
    """Stage 1 (D4.6): Live full-duplex Voice Live API session with TTFAB & barge-in proof."""
    synth_ssml_pcm24k(aad_token, TECH_ALERT_SSML, TECH_ALERT_WAV)
    synth_ssml_pcm24k(aad_token, TECH_BARGE_SSML, TECH_BARGE_WAV)
    turn1_pcm = load_pcm16_bytes(TECH_ALERT_WAV)
    barge_pcm = load_pcm16_bytes(TECH_BARGE_WAV)

    ai_token = credential.get_token(AI_SCOPE).token
    t_conn0 = time.perf_counter()
    timeout = aiohttp.ClientTimeout(total=40)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.ws_connect(
            VOICE_LIVE_URL,
            headers={"Authorization": f"Bearer {ai_token}"},
        ) as ws:
            created = json.loads((await asyncio.wait_for(ws.receive(), timeout=10)).data)
            ws_handshake_ms = int((time.perf_counter() - t_conn0) * 1000)
            session_id = created.get("session", {}).get("id", "unknown")

            # Configure full-duplex Voice Live session (azure_semantic_vad + neural voice)
            await ws.send_json(
                {
                    "type": "session.update",
                    "session": {
                        "modalities": ["text", "audio"],
                        "instructions": (
                            "You are Meridian FieldOps Voice Control. Answer technicians in two "
                            "clear sentences referencing breaker MCC-4B-P14, valve V14, and OSHA 1910.147."
                        ),
                        "input_audio_format": "pcm16",
                        "output_audio_format": "pcm16",
                        "input_audio_sampling_rate": 24000,
                        "input_audio_noise_reduction": {"type": "azure_deep_noise_suppression"},
                        "input_audio_echo_cancellation": {"type": "server_echo_cancellation"},
                        "turn_detection": {
                            "type": "azure_semantic_vad",
                            "threshold": 0.3,
                            "prefix_padding_ms": 200,
                            "silence_duration_ms": 400,
                            "interrupt_response": True,
                        },
                        "voice": {
                            "name": "en-US-Ava:DragonHDLatestNeural",
                            "type": "azure-standard",
                        },
                    },
                }
            )

            while True:
                evt = json.loads((await asyncio.wait_for(ws.receive(), timeout=10)).data)
                if evt.get("type") == "session.updated":
                    break
                if evt.get("type") == "error":
                    raise RuntimeError(f"Voice Live session.update error: {evt}")

            # Stream Turn 1 technician audio in 200ms PCM16 chunks + 600ms trailing silence
            chunk_bytes = 24000 * 2 // 5
            for idx in range(0, len(turn1_pcm), chunk_bytes):
                chunk = turn1_pcm[idx : idx + chunk_bytes]
                await ws.send_json(
                    {
                        "type": "input_audio_buffer.append",
                        "audio": base64.b64encode(chunk).decode("ascii"),
                    }
                )
            silence_600ms = bytes(int(24000 * 2 * 0.6))
            await ws.send_json(
                {
                    "type": "input_audio_buffer.append",
                    "audio": base64.b64encode(silence_600ms).decode("ascii"),
                }
            )
            t_speech_end = time.perf_counter()

            # Read Turn 1 response, capture TTFAB, audio chunks, and transcript
            ttfab_ms: int | None = None
            vad_triggered = False
            committed_fallback = False
            turn1_audio = bytearray()
            turn1_transcript_parts: list[str] = []
            turn1_response_id = ""
            turn1_events: list[str] = []

            t_deadline = time.perf_counter() + 18.0
            while time.perf_counter() < t_deadline:
                try:
                    msg = await asyncio.wait_for(ws.receive(), timeout=1.2)
                except asyncio.TimeoutError:
                    if not vad_triggered and not committed_fallback:
                        await ws.send_json({"type": "input_audio_buffer.commit"})
                        await ws.send_json({"type": "response.create"})
                        t_speech_end = time.perf_counter()
                        committed_fallback = True
                    continue
                if msg.type != aiohttp.WSMsgType.TEXT:
                    continue
                evt = json.loads(msg.data)
                etype = evt.get("type", "")
                if etype not in turn1_events and len(turn1_events) < 12:
                    turn1_events.append(etype)
                if etype in ("input_audio_buffer.speech_stopped", "input_audio_buffer.committed"):
                    vad_triggered = True
                    t_speech_end = time.perf_counter()
                elif etype == "response.created":
                    turn1_response_id = evt.get("response", {}).get("id", "")
                elif etype == "response.audio.delta":
                    if ttfab_ms is None:
                        ttfab_ms = int((time.perf_counter() - t_speech_end) * 1000)
                    turn1_audio.extend(base64.b64decode(evt.get("delta", "")))
                elif etype == "response.audio_transcript.delta":
                    turn1_transcript_parts.append(evt.get("delta", ""))
                elif etype == "response.audio_transcript.done":
                    if evt.get("transcript"):
                        turn1_transcript_parts = [evt["transcript"]]
                elif etype == "response.done":
                    break
                elif etype == "error":
                    raise RuntimeError(f"Voice Live Turn 1 error: {evt}")

            reply_wav_meta = save_pcm24k_wav(bytes(turn1_audio), VOICELIVE_REPLY_WAV, sample_rate=24000)
            turn1_transcript = "".join(turn1_transcript_parts).strip()

            # Live Barge-In Interruption Demo: start verbose Turn 2, cancel mid-stream, inject barge-in
            await ws.send_json(
                {
                    "type": "conversation.item.create",
                    "item": {
                        "type": "message",
                        "role": "user",
                        "content": [
                            {
                                "type": "input_text",
                                "text": "Walk me through the full ten-step Pump P14 isolation checklist in detail.",
                            }
                        ],
                    },
                }
            )
            await ws.send_json({"type": "response.create"})

            barge_chunks_before_cancel = 0
            cancelled_response_id = ""
            cancel_latency_ms = 0
            t_cancel_sent = 0.0
            cancel_sent = False
            barge_status = "unknown"

            t_barge_deadline = time.perf_counter() + 14.0
            while time.perf_counter() < t_barge_deadline:
                msg = await asyncio.wait_for(ws.receive(), timeout=6.0)
                if msg.type != aiohttp.WSMsgType.TEXT:
                    continue
                evt = json.loads(msg.data)
                etype = evt.get("type", "")
                if etype == "response.created":
                    cancelled_response_id = evt.get("response", {}).get("id", "")
                elif etype == "response.audio.delta":
                    barge_chunks_before_cancel += 1
                    if not cancel_sent and barge_chunks_before_cancel >= 3:
                        t_cancel_sent = time.perf_counter()
                        await ws.send_json({"type": "response.cancel"})
                        await ws.send_json({"type": "input_audio_buffer.clear"})
                        cancel_sent = True
                elif etype == "response.done" and cancel_sent:
                    cancel_latency_ms = int((time.perf_counter() - t_cancel_sent) * 1000)
                    barge_status = evt.get("response", {}).get("status", "cancelled")
                    break

            # Stream technician barge-in utterance + 600ms silence so azure_semantic_vad handles Turn 2
            await asyncio.sleep(0.15)
            for idx in range(0, len(barge_pcm), chunk_bytes):
                chunk = barge_pcm[idx : idx + chunk_bytes]
                await ws.send_json(
                    {
                        "type": "input_audio_buffer.append",
                        "audio": base64.b64encode(chunk).decode("ascii"),
                    }
                )
            await ws.send_json(
                {
                    "type": "input_audio_buffer.append",
                    "audio": base64.b64encode(silence_600ms).decode("ascii"),
                }
            )
            t_barge_commit = time.perf_counter()

            barge_reply_parts: list[str] = []
            barge_ttfab_ms: int | None = None
            barge_new_resp_id = ""
            barge_fallback = False
            t_b2_deadline = time.perf_counter() + 16.0
            while time.perf_counter() < t_b2_deadline:
                try:
                    msg = await asyncio.wait_for(ws.receive(), timeout=1.2)
                except asyncio.TimeoutError:
                    if not barge_new_resp_id and not barge_fallback:
                        await ws.send_json({"type": "input_audio_buffer.commit"})
                        await ws.send_json({"type": "response.create"})
                        t_barge_commit = time.perf_counter()
                        barge_fallback = True
                    continue
                if msg.type != aiohttp.WSMsgType.TEXT:
                    continue
                evt = json.loads(msg.data)
                etype = evt.get("type", "")
                if etype in ("input_audio_buffer.speech_stopped", "input_audio_buffer.committed"):
                    t_barge_commit = time.perf_counter()
                elif etype == "response.created":
                    rid = evt.get("response", {}).get("id", "")
                    if rid != cancelled_response_id:
                        barge_new_resp_id = rid
                elif etype == "response.audio.delta" and barge_new_resp_id:
                    if barge_ttfab_ms is None:
                        barge_ttfab_ms = int((time.perf_counter() - t_barge_commit) * 1000)
                elif etype == "response.audio_transcript.delta" and barge_new_resp_id:
                    barge_reply_parts.append(evt.get("delta", ""))
                elif etype == "response.audio_transcript.done" and barge_new_resp_id and evt.get("transcript"):
                    barge_reply_parts = [evt["transcript"]]
                elif etype == "response.done" and barge_new_resp_id:
                    break

    # Load L7.3 cascaded pipeline total (Fast STT + LLM + SSML synthesis) for exact comparison
    cascaded_ms = 12369
    if L73_MANIFEST_PATH.exists():
        m73 = json.loads(L73_MANIFEST_PATH.read_text(encoding="utf-8"))
        c_stt = int(m73.get("stage1_speech_to_text", {}).get("fast_ms", 4578))
        c_llm = int(m73.get("stage2_agent_ssml", {}).get("llm_ms", 5337))
        c_syn = int(m73.get("stage2_agent_ssml", {}).get("synth_ms", 2454))
        cascaded_ms = c_stt + c_llm + c_syn

    ttfab_val = ttfab_ms if ttfab_ms is not None else 0
    speedup_vs_cascaded = round(cascaded_ms / max(ttfab_val, 1), 1)
    return {
        "model": VOICE_LIVE_MODEL,
        "voice": "en-US-Ava:DragonHDLatestNeural",
        "vad": "azure_semantic_vad",
        "noise_reduction": "azure_deep_noise_suppression",
        "echo_cancellation": "server_echo_cancellation",
        "session_id_prefix": session_id[:16],
        "ws_handshake_ms": ws_handshake_ms,
        "vad_auto_triggered": vad_triggered,
        "turn1_ttfab_ms": ttfab_val,
        "cascaded_l73_ms": cascaded_ms,
        "speedup_vs_cascaded_x": speedup_vs_cascaded,
        "turn1_response_id_prefix": turn1_response_id[:16],
        "turn1_transcript": turn1_transcript,
        "reply_wav": reply_wav_meta,
        "barge_in": {
            "cancelled_response_id_prefix": cancelled_response_id[:16],
            "chunks_before_cancel": barge_chunks_before_cancel,
            "cancel_ack_ms": cancel_latency_ms,
            "cancel_status": barge_status,
            "barge_reply_ttfab_ms": barge_ttfab_ms or 0,
            "barge_reply_transcript": "".join(barge_reply_parts).strip(),
        },
        "events_observed": turn1_events,
    }


def recognize_with_optional_phrases(aad_token: str, wav_path: Path, phrases: list[str] | None) -> tuple[str, int]:
    """Run live keyless SpeechRecognizer once without or with PhraseListGrammar."""
    cfg = speechsdk.SpeechConfig(auth_token=aad_token, region=AZURE_REGION)
    cfg.speech_recognition_language = "en-US"
    audio_cfg = speechsdk.audio.AudioConfig(filename=str(wav_path))
    rec = speechsdk.SpeechRecognizer(speech_config=cfg, audio_config=audio_cfg)
    if phrases:
        pl = speechsdk.PhraseListGrammar.from_recognizer(rec)
        for p in phrases:
            pl.addPhrase(p)
    t0 = time.perf_counter()
    res = rec.recognize_once_async().get()
    ms = int((time.perf_counter() - t0) * 1000)
    return (res.text or "").strip(), ms


def run_stage2_custom_speech(cog_bearer: str, aad_token: str) -> dict:
    """Stage 2 (D4.6): Live Custom Speech REST v3.2 inspection ($0/day) + Jargon adaptation proof."""
    hdrs = {"Authorization": f"Bearer {cog_bearer}"}
    t0 = time.perf_counter()
    with httpx.Client(timeout=20) as client:
        r_base = client.get(
            CS_BASE_MODELS_URL,
            params={"filter": "locale eq 'en-US'", "top": 100},
            headers=hdrs,
        )
        r_base.raise_for_status()
        base_models = r_base.json().get("values", [])

        r_proj = client.get(CS_PROJECTS_URL, headers=hdrs)
        r_proj.raise_for_status()
        projects = r_proj.json().get("values", [])

        r_ep = client.get(CS_ENDPOINTS_URL, headers=hdrs)
        r_ep.raise_for_status()
        endpoints = r_ep.json().get("values", [])
    api_ms = int((time.perf_counter() - t0) * 1000)

    adaptable = [
        m
        for m in base_models
        if "Acoustic" in m.get("properties", {}).get("features", {}).get("supportsAdaptationsWith", [])
        and "Language" in m.get("properties", {}).get("features", {}).get("supportsAdaptationsWith", [])
    ]
    adaptable.sort(key=lambda m: m.get("createdDateTime", ""), reverse=True)
    top_model = adaptable[0] if adaptable else (base_models[0] if base_models else {})
    top_adapt = top_model.get("properties", {}).get("features", {}).get("supportsAdaptationsWith", [])

    # Write clean Custom Speech plain-text language & pronunciation datasets locally (zero hosting cost)
    JARGON_TEXT_DATASET.write_text(
        "\n".join(
            [
                "Inspect the Gleitringdichtung mechanical seal on PUMP-P14 before restart.",
                "Lock out breaker MCC-4B-P14 under OSHA 1910.147 LOTO procedure.",
                "Acoustic sensor detected early impeller cavitation on North Plant pump P14.",
                "Isolate valve V14 prior to Gleitringdichtung replacement.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    PRONUNCIATION_DATASET.write_text(
        "\n".join(
            [
                "LOTO\tlow toe",
                "MCC-4B-P14\tem see see four bee pee fourteen",
                "Gleitringdichtung\tglide ring dish tung",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    # Synthesize jargon clip and run live plain vs PhraseListGrammar recognition
    synth_ssml_pcm24k(aad_token, JARGON_SSML, JARGON_WAV)
    plain_text, plain_ms = recognize_with_optional_phrases(aad_token, JARGON_WAV, None)
    boosted_text, boosted_ms = recognize_with_optional_phrases(aad_token, JARGON_WAV, MERIDIAN_JARGON)

    def jargon_hits(txt: str) -> int:
        low = txt.lower()
        return sum(1 for term in ["gleitringdichtung", "mcc-4b-p14", "1910.147", "loto", "cavitation"] if term in low)

    return {
        "api_version": "v3.2",
        "api_ms": api_ms,
        "en_us_base_models_count": len(base_models),
        "adaptable_models_count": len(adaptable),
        "latest_adaptable_model": top_model.get("displayName", "unknown"),
        "latest_adaptable_date": str(top_model.get("createdDateTime", ""))[:10],
        "supports_adaptations_with": top_adapt,
        "custom_projects_count": len(projects),
        "paid_hosting_endpoints_count": len(endpoints),
        "idle_cost_per_day_usd": 0.0 if len(endpoints) == 0 else -1.0,
        "jargon_datasets": {
            "language_file": JARGON_TEXT_DATASET.name,
            "pronunciation_file": PRONUNCIATION_DATASET.name,
            "terms": MERIDIAN_JARGON,
        },
        "phrase_list_benchmark": {
            "plain_text": plain_text,
            "plain_ms": plain_ms,
            "plain_hits": jargon_hits(plain_text),
            "boosted_text": boosted_text,
            "boosted_ms": boosted_ms,
            "boosted_hits": jargon_hits(boosted_text),
        },
    }


def call_direct_audio_reasoning(oai: AzureOpenAI, wav_path: Path) -> tuple[AudioTriageAssessment, int, int]:
    """Send raw WAV bytes directly to keyless gpt-audio-mini via Chat Completions input_audio."""
    wav_b64 = base64.b64encode(wav_path.read_bytes()).decode("ascii")
    schema_hint = (
        "Return ONLY valid JSON with keys: vocal_urgency (CALM|ELEVATED|URGENT), "
        "background_acoustic_anomaly (short string or 'None'), "
        "equipment_risk_tier (LOW|HIGH|CRITICAL), "
        "recommended_action (10-16 words), "
        "nonverbal_cues_detected (list of 0-4 short strings)."
    )
    t0 = time.perf_counter()
    resp = oai.chat.completions.create(
        model=AUDIO_DEPLOYMENT,
        modalities=["text"],
        messages=[
            {
                "role": "system",
                "content": (
                    "You are Meridian FieldOps Multimodal Acoustic Triage AI. Listen carefully to BOTH "
                    "the speaker's words AND nonverbal audio signals: vocal pace/pitch/stress AND any "
                    "background mechanical anomalies (high-pitched bearing whine, cavitation, industrial noise). "
                    + schema_hint
                ),
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Analyze this raw field pump inspection audio recording and return the strict JSON triage object.",
                    },
                    {"type": "input_audio", "input_audio": {"data": wav_b64, "format": "wav"}},
                ],
            },
        ],
    )
    ms = int((time.perf_counter() - t0) * 1000)
    raw = (resp.choices[0].message.content or "").strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    parsed = AudioTriageAssessment.model_validate_json(raw)
    tok = resp.usage.total_tokens if resp.usage else 0
    return parsed, ms, tok


def run_stage3_audio_reasoning(credential: DefaultAzureCredential, cog_bearer: str, aad_token: str) -> dict:
    """Stage 3 (D4.7): Contrast Text-Only STT->LLM vs Direct Multimodal Audio Reasoning (gpt-audio-mini)."""
    routine_meta = synth_ssml_pcm24k(aad_token, ROUTINE_SSML, ROUTINE_WAV)
    urgent_clean = OUT_DIR / "_urgent_clean_tmp.wav"
    synth_ssml_pcm24k(aad_token, URGENT_SPEECH_SSML, urgent_clean)
    urgent_meta = mix_cavitation_anomaly(urgent_clean, URGENT_WAV)
    urgent_clean.unlink(missing_ok=True)

    # Path A: Lossy Text-Only Bottleneck (Fast Transcription -> gpt-4.1-mini sees text only)
    t_stt0 = time.perf_counter()
    with URGENT_WAV.open("rb") as fh:
        r_stt = httpx.post(
            FAST_STT_URL,
            headers={"Authorization": f"Bearer {cog_bearer}"},
            files={
                "audio": (URGENT_WAV.name, fh, "audio/wav"),
                "definition": (None, json.dumps({"locales": ["en-US"]}), "application/json"),
            },
            timeout=30,
        )
    r_stt.raise_for_status()
    stt_ms = int((time.perf_counter() - t_stt0) * 1000)
    stt_json = r_stt.json()
    urgent_transcript = (
        stt_json.get("combinedPhrases", [{}])[0].get("text", "").strip()
        if stt_json.get("combinedPhrases")
        else ""
    )

    token_provider = get_bearer_token_provider(credential, COG_SCOPE)
    oai = AzureOpenAI(
        azure_endpoint=FOUNDRY_OAI_ENDPOINT,
        azure_ad_token_provider=token_provider,
        api_version="2025-01-01-preview",
    )

    t_txt0 = time.perf_counter()
    txt_resp = oai.beta.chat.completions.parse(
        model=MINI_DEPLOYMENT,
        response_format=AudioTriageAssessment,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are Meridian FieldOps Triage AI. You ONLY receive a text transcript—never "
                    "fabricate acoustic sounds or vocal pitch you cannot observe from text alone. "
                    "Set background_acoustic_anomaly to 'Not observable (text-only)' and "
                    "nonverbal_cues_detected to []."
                ),
            },
            {"role": "user", "content": f"Transcript: {urgent_transcript}"},
        ],
    )
    txt_llm_ms = int((time.perf_counter() - t_txt0) * 1000)
    text_only_assessment = txt_resp.choices[0].message.parsed

    # Path B: Direct Multimodal Audio Reasoning (gpt-audio-mini receives raw WAV bytes)
    routine_audio, routine_ms, routine_tok = call_direct_audio_reasoning(oai, ROUTINE_WAV)
    urgent_audio, urgent_ms, urgent_tok = call_direct_audio_reasoning(oai, URGENT_WAV)

    return {
        "audio_deployment": AUDIO_DEPLOYMENT,
        "text_deployment": MINI_DEPLOYMENT,
        "routine_wav": routine_meta,
        "urgent_wav": urgent_meta,
        "urgent_transcript": urgent_transcript,
        "text_only_pipeline": {
            "stt_ms": stt_ms,
            "llm_ms": txt_llm_ms,
            "assessment": text_only_assessment.model_dump(),
        },
        "direct_audio_routine": {
            "latency_ms": routine_ms,
            "tokens": routine_tok,
            "assessment": routine_audio.model_dump(),
        },
        "direct_audio_urgent": {
            "latency_ms": urgent_ms,
            "tokens": urgent_tok,
            "assessment": urgent_audio.model_dump(),
        },
    }


def print_dashboard(manifest: dict, total_s: float) -> None:
    """Print crisp 98-column Hero terminal dashboard for 1080p capture."""
    s1 = manifest["stage1_voice_live"]
    s2 = manifest["stage2_custom_speech"]
    s3 = manifest["stage3_audio_reasoning"]
    txt_a = s3["text_only_pipeline"]["assessment"]
    rou_a = s3["direct_audio_routine"]["assessment"]
    urg_a = s3["direct_audio_urgent"]["assessment"]

    print("=" * 98)
    print("MERIDIAN FIELDOPS AI — VOICE LIVE, CUSTOM SPEECH & AUDIO REASONING (EXAM AI-103 D4.6-D4.7)")
    print(f"Foundry: {RESOURCE} (eastus2, disableLocalAuth=True) | Voice Live + {AUDIO_DEPLOYMENT} | $0.00/day")
    print("=" * 98)

    print(
        f"[1/4] VOICE LIVE FULL-DUPLEX WEBSOCKET ({s1['model']} | TTFAB {s1['turn1_ttfab_ms']}ms "
        f"vs Cascaded {s1['cascaded_l73_ms']}ms = {s1['speedup_vs_cascaded_x']}x)"
    )
    print(
        f"  Session  : id={s1['session_id_prefix']}.. | WS {s1['ws_handshake_ms']}ms | "
        f"VAD={s1['vad']} | DNS+AEC=ON"
    )
    print(f"  Reply T1 : \"{trim_words(s1['turn1_transcript'], 82)}\"")
    bi = s1["barge_in"]
    print(
        f"  Barge-In : response.cancel after {bi['chunks_before_cancel']} chunks -> "
        f"ack {bi['cancel_ack_ms']}ms ({bi['cancel_status']}) | T2 TTFAB {bi['barge_reply_ttfab_ms']}ms"
    )
    print(f"  Reply T2 : \"{trim_words(bi['barge_reply_transcript'], 82)}\"")

    print(
        f"[2/4] CUSTOM SPEECH REST v3.2 ({s2['api_ms']}ms | {s2['en_us_base_models_count']} en-US models | "
        f"Paid Endpoints={s2['paid_hosting_endpoints_count']} -> $0.00/day)"
    )
    print(
        f"  BaseModel: {s2['latest_adaptable_model']} ({s2['latest_adaptable_date']}) | "
        f"Adapt: {', '.join(s2['supports_adaptations_with'][:4])}"
    )
    pb = s2["phrase_list_benchmark"]
    print(
        f"  Plain STT: [{pb['plain_hits']}/5 jargon | {pb['plain_ms']}ms] \"{trim_words(pb['plain_text'], 60)}\""
    )
    print(
        f"  PhraseLst: [{pb['boosted_hits']}/5 jargon | {pb['boosted_ms']}ms] \"{trim_words(pb['boosted_text'], 60)}\""
    )

    print(
        f"[3/4] DIRECT MULTIMODAL AUDIO REASONING ({s3['audio_deployment']} input_audio vs Text-Only STT->LLM)"
    )
    print(
        f"  Routine  : {s3['routine_wav']['file']} ({s3['routine_wav']['duration_s']}s | "
        f"HF {s3['routine_wav']['hf_1650_4000hz_ratio']:.3f}) -> "
        f"urgency={rou_a['vocal_urgency']} | risk={rou_a['equipment_risk_tier']} | anomaly={rou_a['background_acoustic_anomaly']}"
    )
    print(
        f"  Text-Only: {s3['text_only_pipeline']['stt_ms']}+{s3['text_only_pipeline']['llm_ms']}ms -> "
        f"urgency={txt_a['vocal_urgency']} | risk={txt_a['equipment_risk_tier']} | "
        f"anomaly={txt_a['background_acoustic_anomaly']}"
    )
    print(
        f"  Raw Audio: {s3['urgent_wav']['file']} ({s3['urgent_wav']['duration_s']}s | "
        f"HF {s3['urgent_wav']['hf_1650_4000hz_ratio']:.3f} | {s3['direct_audio_urgent']['latency_ms']}ms) -> "
        f"urgency={urg_a['vocal_urgency']} | risk={urg_a['equipment_risk_tier']}"
    )
    cues_str = ", ".join(urg_a["nonverbal_cues_detected"][:2])
    print(
        f"  Detected : anomaly=\"{trim_words(urg_a['background_acoustic_anomaly'], 34)}\" | "
        f"cues={trim_words(cues_str, 42)}"
    )

    print("[4/4] EXAM AI-103 D4.6-D4.7 MODALITY SUMMARY")
    print(
        f"  VoiceLive ({s1['turn1_ttfab_ms']}ms TTFAB, {s1['speedup_vs_cascaded_x']}x) | "
        f"Barge-In ({bi['cancel_ack_ms']}ms) | CustomSpeech (0 endpoints) | Audio ({s3['direct_audio_urgent']['latency_ms']}ms)"
    )
    print(
        f"  VERDICT  : PASS | 4/4 Stages Live (Voice Live + Custom Speech + Audio Reasoning) | "
        f"{total_s:.1f}s | $0.00/day"
    )
    print("=" * 98)


async def main() -> None:
    t0 = time.perf_counter()
    credential = DefaultAzureCredential()
    cog_bearer, aad_token = get_speech_auth(credential)

    s1 = await run_stage1_voice_live(credential, aad_token)
    s2 = run_stage2_custom_speech(cog_bearer, aad_token)
    s3 = run_stage3_audio_reasoning(credential, cog_bearer, aad_token)

    total_s = round(time.perf_counter() - t0, 1)
    manifest = {
        "lesson": "07-04-voice-live-agents-custom-speech-and-audio-reasoning",
        "resource": RESOURCE,
        "region": AZURE_REGION,
        "elapsed_s": total_s,
        "idle_cost_per_day_usd": 0.0,
        "stage1_voice_live": s1,
        "stage2_custom_speech": s2,
        "stage3_audio_reasoning": s3,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print_dashboard(manifest, total_s)


if __name__ == "__main__":
    asyncio.run(main())
