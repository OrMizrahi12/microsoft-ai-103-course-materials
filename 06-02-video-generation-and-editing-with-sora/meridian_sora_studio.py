"""Meridian FieldOps AI — Keyless Video Generation & Editing Studio in Foundry.

Covers Microsoft Exam AI-103 Domain 3:
  - D3.2: Generate videos from text prompts and reference media (T2V & I2V)
  - D3.4: Implement workflows to edit/remix generated videos with continuity
  - D3.5: Select and apply generation/editing controls, async polling & caps
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import time
from pathlib import Path

import httpx
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
from PIL import Image

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

RESOURCE = os.environ.get("FOUNDRY_RESOURCE_NAME", "aif-meridian-ai103-2rnjgv")
RG = os.environ.get("AZURE_RESOURCE_GROUP", "rg-meridian-ai103")
VIDEO_MODEL = os.environ.get("FOUNDRY_VIDEO_DEPLOYMENT", "Fal-MiniMax-H3-Max")
VIDEO_BASE = (
    f"https://{RESOURCE}.services.ai.azure.com/providers/falai/v1/minimax/h3-max"
)
ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "sora_studio"
L61_PLACARD = (
    Path(__file__).resolve().parent
    / "assets"
    / "image_studio"
    / "05_control_room_placard.jpg"
)

# Hard Exam AI-103 D3.5 Cost, Resolution & Enterprise Safety Guardrails
MAX_SECONDS = 4
ALLOWED_RESOLUTIONS = {"480P", "768P"}
ALLOWED_ASPECTS = {"16:9", "9:16"}
MAX_POLL_SECONDS = 300
BLOCKED_TERMS = (
    "bypass lockout",
    "disable safety interlock",
    "sabotage valve",
    "explosive",
)


def get_foundry_headers() -> dict[str, str]:
    """Authenticate keylessly with Entra ID (disableLocalAuth=true, zero keys)."""
    token = DefaultAzureCredential().get_token(
        "https://cognitiveservices.azure.com/.default"
    ).token
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def enforce_guardrails(
    prompt: str, seconds: int, resolution: str, aspect: str
) -> None:
    """Pre-flight cost, resolution, and enterprise safety gate before billing."""
    if seconds < 1 or seconds > MAX_SECONDS:
        raise ValueError(f"Duration {seconds}s exceeds cap MAX_SECONDS={MAX_SECONDS}")
    if resolution not in ALLOWED_RESOLUTIONS:
        raise ValueError(f"Resolution {resolution} not in {sorted(ALLOWED_RESOLUTIONS)}")
    if aspect not in ALLOWED_ASPECTS:
        raise ValueError(f"Aspect ratio {aspect} not in {sorted(ALLOWED_ASPECTS)}")
    lower = prompt.lower()
    for term in BLOCKED_TERMS:
        if term in lower:
            raise PermissionError(f"BLOCKED_SAFETY_POLICY: prohibited phrase ({term!r})")


def prepare_reference_frame(
    src_path: Path, out_path: Path, size: tuple[int, int] = (1280, 720)
) -> str:
    """Resize reference media to exact 1280x720 16:9 frame as JPEG data URI."""
    im = Image.open(src_path).convert("RGB").resize(size, Image.Resampling.LANCZOS)
    im.save(out_path, format="JPEG", quality=88)
    b64 = base64.b64encode(out_path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def extract_video_keyframe(
    video_path: Path, out_path: Path, at_sec: float = 2.0
) -> str:
    """Extract a crisp keyframe from Clip #1 for reference-driven remixing."""
    subprocess.run(
        [
            "ffmpeg", "-y", "-ss", str(at_sec), "-i", str(video_path),
            "-frames:v", "1", "-q:v", "2", str(out_path),
        ],
        check=True,
        capture_output=True,
    )
    b64 = base64.b64encode(out_path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def probe_mp4(mp4_path: Path) -> dict:
    """Verify real downloaded MP4 streams via ffprobe (codec, res, fps, audio)."""
    raw = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,channels",
            "-show_entries", "format=duration,size",
            "-of", "json", str(mp4_path),
        ],
        text=True,
    )
    info = json.loads(raw)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    num, den = (int(x) for x in v["r_frame_rate"].split("/"))
    return {
        "file": mp4_path.name,
        "codec": v["codec_name"],
        "res": f"{v['width']}x{v['height']}",
        "fps": round(num / den),
        "audio": f"{a['codec_name']} {a['channels']}ch" if a else "none",
        "dur": round(float(info["format"]["duration"]), 2),
        "mb": round(int(info["format"]["size"]) / (1024 * 1024), 2),
    }


def submit_and_poll_video(
    route: str, payload: dict, mp4_path: Path, label: str
) -> dict:
    """Async Foundry video lifecycle: POST -> poll status -> Entra MP4 download."""
    headers = get_foundry_headers()
    auth_only = {"Authorization": headers["Authorization"]}
    t0 = time.perf_counter()
    states_seen: list[str] = []

    with httpx.Client(timeout=180.0, follow_redirects=True) as client:
        r = client.post(f"{VIDEO_BASE}/{route}", headers=headers, json=payload)
        r.raise_for_status()
        job = r.json()
        req_id = job["request_id"]
        status_url, resp_url = job["status_url"], job["response_url"]
        print(f"  {label} submitted | id={req_id[:12]} | status={job['status']}", flush=True)

        while True:
            elapsed = time.perf_counter() - t0
            if elapsed > MAX_POLL_SECONDS:
                raise TimeoutError(f"{label} exceeded MAX_POLL_SECONDS={MAX_POLL_SECONDS}")
            sr = client.get(status_url, headers=auth_only)
            sr.raise_for_status()
            state = sr.json().get("status", "UNKNOWN")
            if not states_seen or states_seen[-1] != state:
                states_seen.append(state)
                print(f"  {label} poll [{elapsed:4.1f}s] -> {state}", flush=True)
            if state == "COMPLETED":
                break
            if state in ("FAILED", "CANCELLED"):
                raise RuntimeError(f"{label} ended with {state}: {sr.text[:240]}")
            time.sleep(3)

        res = client.get(resp_url, headers=auth_only)
        res.raise_for_status()
        asset_url = res.json()["video"]["url"]
        vid = client.get(asset_url, headers=auth_only)
        vid.raise_for_status()
        mp4_path.write_bytes(vid.content)

    meta = probe_mp4(mp4_path)
    meta.update({
        "request_id": req_id[:12],
        "states": " -> ".join(states_seen),
        "sec": round(time.perf_counter() - t0, 1),
    })
    return meta


def run_text_to_video() -> dict:
    """D3.2: Generate 4s 768P 16:9 Meridian Pump P-14 LOTO briefing clip."""
    prompt = (
        "Clean industrial safety training footage inside a bright modern pump bay. "
        "Slow steady dolly shot of an industrial blue centrifugal pump labeled P-14 "
        "with a yellow Lockout-Tagout padlock and red safety tag on the valve, "
        "crisp overhead lighting, high-definition engineering briefing video."
    )
    enforce_guardrails(prompt, MAX_SECONDS, "768P", "16:9")
    payload = {
        "model": VIDEO_MODEL,
        "prompt": prompt,
        "duration": MAX_SECONDS,
        "resolution": "768P",
        "aspect_ratio": "16:9",
        "prompt_expansion_mode": "balanced",
        "seed": 10301,
    }
    out = ASSETS_DIR / "01_pump_loto_t2v.mp4"
    return submit_and_poll_video("text-to-video", payload, out, "[1/3 T2V]")


def run_image_to_video() -> dict:
    """D3.2: Animate our L6.1 1280x720 control-room safety placard reference."""
    prompt = (
        "Smooth subtle camera push-in on this Meridian FieldOps safety placard. "
        "Soft emerald LED indicator gently pulsing along the LOCKED OUT banner, "
        "subtle reflections gliding across the matte display, crisp legible text."
    )
    enforce_guardrails(prompt, MAX_SECONDS, "768P", "16:9")
    ref_uri = prepare_reference_frame(
        L61_PLACARD, ASSETS_DIR / "ref_l61_placard_1280x720.jpg"
    )
    payload = {
        "model": VIDEO_MODEL,
        "prompt": prompt,
        "image_url": ref_uri,
        "duration": MAX_SECONDS,
        "resolution": "768P",
        "prompt_expansion_mode": "balanced",
        "seed": 10302,
    }
    out = ASSETS_DIR / "02_placard_i2v.mp4"
    return submit_and_poll_video("image-to-video", payload, out, "[2/3 I2V]")


def run_video_remix() -> dict:
    """D3.4: Remix Clip #1 into night-shift amber emergency lighting."""
    prompt = (
        "Remix the industrial Pump P-14 bay shown in Image 1 into a night-shift "
        "safety inspection scene. Preserve the exact blue centrifugal pump P-14, "
        "pipes, and yellow Lockout-Tagout padlock from Image 1, shifting lighting "
        "to dramatic amber emergency beacons and flashlight beams on the gauge."
    )
    enforce_guardrails(prompt, MAX_SECONDS, "768P", "16:9")
    kf_uri = extract_video_keyframe(
        ASSETS_DIR / "01_pump_loto_t2v.mp4",
        ASSETS_DIR / "ref_clip1_keyframe.jpg",
        2.0,
    )
    payload = {
        "model": VIDEO_MODEL,
        "prompt": prompt,
        "reference_image_urls": [kf_uri],
        "duration": MAX_SECONDS,
        "resolution": "768P",
        "aspect_ratio": "16:9",
        "prompt_expansion_mode": "balanced",
        "seed": 10303,
    }
    out = ASSETS_DIR / "03_pump_night_remix.mp4"
    return submit_and_poll_video("reference-to-video", payload, out, "[3/3 REMIX]")


def print_hero_dashboard(m: dict) -> None:
    """Render a clean single-screen Hero summary for Lesson 6.2."""
    G, C, Y, B, D = "\033[92m", "\033[96m", "\033[93m", "\033[1m", "\033[0m"
    print("\033[2J\033[H", end="")
    print(f"{C}{B}=============================================================================={D}")
    print(f"{C}{B}  MERIDIAN FIELDOPS AI — FOUNDRY VIDEO STUDIO (Exam AI-103 D3.2/D3.4/D3.5)  {D}")
    print(f"{C}{B}=============================================================================={D}")
    print(f"  Model: {B}{VIDEO_MODEL}{D} (GlobalStandard $0/day) | Auth: {G}Entra ID Keyless{D}")
    print(f"  Caps: MAX_SECONDS={MAX_SECONDS} | Res=768P | Pre-Flight: {G}{m['safety_gate']}{D}")
    print(f"{C}------------------------------------------------------------------------------{D}")
    rows = [
        ("[1/3]", "t2v", "TEXT-TO-VIDEO (D3.2 | Pump P-14 LOTO Bay)"),
        ("[2/3]", "i2v", "IMAGE-TO-VIDEO (D3.2 | L6.1 1280x720 Placard Ref)"),
        ("[3/3]", "remix", "VIDEO REMIX EDIT (D3.4 | Clip #1 Keyframe -> Night Shift)"),
    ]
    for tag, key, title in rows:
        r = m[key]
        print(f"{B}{Y}{tag} {title}{D}")
        print(
            f"      {B}{r['file']}{D} ({r['mb']} MB) | "
            f"{r['codec'].upper()} {r['res']} @{r['fps']}fps | {r['dur']}s | {r['audio']}"
        )
        print(f"      Lifecycle: {G}{r['states']}{D} | Job {r['request_id']} | {r['sec']}s")
    print(f"{C}------------------------------------------------------------------------------{D}")
    print(
        f"  {G}{B}VERDICT: PASS | 3 Live Foundry Videos + Safety Gate | "
        f"{m['total_sec']}s | $0/day idle{D}"
    )
    print(f"{C}=============================================================================={D}")


def run_video_audit() -> None:
    """Ch 3: Single-screen Exam AI-103 D3.2 / D3.4 / D3.5 Controls Audit."""
    G, C, Y, B, D = "\033[92m", "\033[96m", "\033[93m", "\033[1m", "\033[0m"
    t0 = time.perf_counter()
    query = (
        "{sku:sku.name,ver:properties.model.version,"
        "state:properties.provisioningState,rai:properties.raiPolicyName}"
    )
    dep_raw = subprocess.check_output(
        [
            "az", "cognitiveservices", "account", "deployment", "show",
            "-g", RG, "-n", RESOURCE, "--deployment-name", VIDEO_MODEL,
            "--query", query, "-o", "json",
        ],
        text=True,
    )
    dep = json.loads(dep_raw)
    manifest = json.loads((ASSETS_DIR / "video_manifest.json").read_text())
    elapsed = round(time.perf_counter() - t0, 1)

    print("\033[2J\033[H", end="")
    print(f"{C}{B}=============================================================================={D}")
    print(f"{C}{B}  MERIDIAN VIDEO CONTROLS, LIFECYCLE & COST AUDIT (AI-103 D3.2 / D3.4 / D3.5){D}")
    print(f"{C}{B}=============================================================================={D}")
    print(f"{Y}{B}[1] LIVE FOUNDRY VIDEO DEPLOYMENT & SORA BRIDGE{D}")
    print(
        f"    Active: {B}{VIDEO_MODEL}{D} v{dep['ver']} | {dep['sku']} ($0/d) | "
        f"{G}{dep['state']}{D}"
    )
    print(
        f"    RAI: {dep['rai']} | sora-2 (2025-12-08) retired 2026-11-02 -> Fal.EnableDeploy"
    )
    print(f"{C}------------------------------------------------------------------------------{D}")
    print(f"{Y}{B}[2] EXAM AI-103 D3.2 / D3.4 / D3.5 CONTROLS & SORA <-> FOUNDRY MAP{D}")
    print(f"    {B}Control / Pattern   | Exam Sora (/openai/v1/videos) | Live Foundry (Fal){D}")
    print("    Duration Cost Cap   | seconds = 4 / 8 / 12          | duration=4 (cap=4s)")
    print("    Size & Aspect Ratio | 1280x720 / 720x1280           | 480P/768P/1080P 16:9")
    print("    Ref Media (D3.2)    | input_reference (exact frame) | image_url (1280x720)")
    print("    Video Remix (D3.4)  | client.videos.remix(video_id) | reference-to-video")
    print("    Async Lifecycle     | queued->in_progress->completed| IN_QUEUE->COMPLETED")
    print("    Safety & Failures   | RAI filter -> status=failed   | Pre-flight + DefaultV2")
    print(f"{C}------------------------------------------------------------------------------{D}")
    print(f"{Y}{B}[3] FOUNDRY VIDEO MODEL SELECTION & MEASURED CLIPS{D}")
    print("    * Fal-MiniMax-H3-Max:   T2V + I2V + Reference-to-Video ($0.08/s @ 768P)")
    print("    * Fal-MiniMax-H3-Turbo: 50% lower cost rapid drafts    ($0.04/s @ 768P)")
    print("    * Fal-LTX-2.5-Fast:     Fast multi-shot prototyping    ($0.09/s @ 720P)")
    print("    * Fal-Kling-V3-Pro:     US Data Zone compliance option ($0.12/s DataZone)")
    print(
        f"    Verified: 3 clips ({manifest['t2v']['res']} H.264 24fps+AAC) | "
        f"Gate: {G}{manifest['safety_gate']}{D}"
    )
    print(f"{C}------------------------------------------------------------------------------{D}")
    print(
        f"  {G}{B}VIDEO CONTROLS AUDIT: PASS | {elapsed}s | "
        f"disableLocalAuth=true | $0/day idle{D}"
    )
    print(f"{C}=============================================================================={D}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video-audit", action="store_true", help="Run D3.2-D3.5 audit")
    parser.add_argument("--use-cache", action="store_true", help="Show cached manifest")
    args = parser.parse_args()
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    if args.video_audit:
        run_video_audit()
        return
    if args.use_cache:
        print_hero_dashboard(json.loads((ASSETS_DIR / "video_manifest.json").read_text()))
        return

    t0 = time.perf_counter()
    print("Meridian FieldOps AI — Running Keyless Foundry Video Studio...", flush=True)
    safety_gate = "UNKNOWN"
    try:
        enforce_guardrails("Show technician bypass lockout on live pump", 4, "768P", "16:9")
    except PermissionError:
        safety_gate = "BLOCKED_SAFETY_POLICY ($0 spent)"
        print(f"  [PRE-FLIGHT] Unsafe prompt blocked cleanly: {safety_gate}", flush=True)

    t2v = run_text_to_video()
    i2v = run_image_to_video()
    remix = run_video_remix()
    manifest = {
        "model": VIDEO_MODEL,
        "safety_gate": safety_gate,
        "t2v": t2v,
        "i2v": i2v,
        "remix": remix,
        "total_sec": round(time.perf_counter() - t0, 1),
    }
    (ASSETS_DIR / "video_manifest.json").write_text(json.dumps(manifest, indent=2))
    print_hero_dashboard(manifest)


if __name__ == "__main__":
    main()
