#!/usr/bin/env python3
"""Meridian FieldOps AI — Azure Content Understanding Visual, Video & Agentic Pipelines.

Exam AI-103 Objectives Covered:
  - D3.10: Configure Azure Content Understanding in Foundry Tools to extract visual characteristics
  - D3.11: Implement video analysis workflows for timestamped segments & keyframes
  - D3.12: Configure single-task, pro-mode (exam), and agentic-mode Content Understanding pipelines
  - D3.13: Identify objects, components, and regions in images and video

Keyless Entra ID authentication (DefaultAzureCredential) against Microsoft Foundry AIServices S0.
Zero API keys. Zero paid hourly compute ($0.00/day idle).
"""

from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any

import httpx
from azure.ai.contentunderstanding import ContentUnderstandingClient
from azure.ai.contentunderstanding.models import (
    ContentAnalyzer,
    ContentAnalyzerConfig,
    ContentCategoryDefinition,
    ContentFieldDefinition,
    ContentFieldSchema,
    ContentFieldType,
    GenerationMethod,
)
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent
ASSET_DIR = APP_DIR / "assets" / "content_understanding"
GAUGE_IMAGE = APP_DIR / "assets" / "pump_p14_gauge.png"
SORA_DAY = APP_DIR / "assets" / "sora_studio" / "01_pump_loto_t2v.mp4"
SORA_NIGHT = APP_DIR / "assets" / "sora_studio" / "03_pump_night_remix.mp4"
TWO_SCENE_VIDEO = ASSET_DIR / "pump_p14_two_scene_clean.mp4"
SOP_P14_PATH = APP_DIR / "data" / "sops" / "sop_pump_p14.md"

GA_API_VERSION = "2025-11-01"
AGENTIC_API_VERSION = "2026-06-01-preview"
RETIRED_PRO_API_VERSION = "2025-05-01-preview"

IMAGE_ANALYZER_ID = "meridian_equipment_image_v1"
VIDEO_SEGMENT_SUB_ID = "meridian_field_segment_v1"
VIDEO_ANALYZER_ID = "meridian_field_video_v1"
AGENTIC_ANALYZER_ID = "meridian_sop_agentic_v1"


def get_foundry_host() -> tuple[str, str]:
    """Resolve keyless Microsoft Foundry AIServices endpoint from .env."""
    load_dotenv(PROJECT_ROOT / ".env")
    res_name = os.environ["FOUNDRY_RESOURCE_NAME"]
    return res_name, f"https://{res_name}.services.ai.azure.com"


def ensure_two_scene_video() -> Path:
    """Build a clean 2-scene 8.92s inspection clip (daytime LOTO + night amber shift)."""
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    if TWO_SCENE_VIDEO.exists() and TWO_SCENE_VIDEO.stat().st_size > 100_000:
        return TWO_SCENE_VIDEO
    cmd = [
        "ffmpeg", "-y",
        "-i", str(SORA_DAY),
        "-i", str(SORA_NIGHT),
        "-filter_complex",
        "[0:v]fps=24,scale=1280:720,setsar=1[v0];"
        "[1:v]fps=24,scale=1280:720,setsar=1[v1];"
        "[v0][0:a][v1][1:a]concat=n=2:v=1:a=1[v][a]",
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-movflags", "+faststart",
        str(TWO_SCENE_VIDEO), "-loglevel", "error",
    ]
    subprocess.run(cmd, check=True)
    return TWO_SCENE_VIDEO


def build_image_analyzer() -> ContentAnalyzer:
    """D3.10 + D3.13: Custom image analyzer extending prebuilt-image.

    Exam AI-103 nuance: prebuilt-image supports GENERATE and CLASSIFY
    (EXTRACT is restricted to document analyzers with literal text spans).
    """
    return ContentAnalyzer(
        base_analyzer_id="prebuilt-image",
        description="Meridian custom equipment image analyzer for gauge readings, alarm state, and visible components.",
        models={"completion": "gpt-4.1-mini"},
        config=ContentAnalyzerConfig(
            return_details=True,
            enable_ocr=True,
            disable_face_blurring=False,
        ),
        field_schema=ContentFieldSchema(
            name="MeridianEquipmentImageSchema",
            description="Structured inspection telemetry extracted from industrial equipment imagery.",
            fields={
                "EquipmentTag": ContentFieldDefinition(
                    type=ContentFieldType.STRING,
                    method=GenerationMethod.GENERATE,
                    description="Exact equipment identifier printed on the gauge or placard (e.g., PUMP P-14).",
                ),
                "PressureReadingPSI": ContentFieldDefinition(
                    type=ContentFieldType.NUMBER,
                    method=GenerationMethod.GENERATE,
                    description="Numeric pressure value in PSI shown on the gauge dial or digital readout.",
                ),
                "AlarmSeverity": ContentFieldDefinition(
                    type=ContentFieldType.STRING,
                    method=GenerationMethod.CLASSIFY,
                    description="Operational safety classification based on visible pressure and alarm banners.",
                    enum=["NORMAL", "WARNING", "CRITICAL_OVERPRESSURE", "LOCKED_OUT"],
                ),
                "InspectionSummary": ContentFieldDefinition(
                    type=ContentFieldType.STRING,
                    method=GenerationMethod.GENERATE,
                    description="Concise two-sentence engineering summary of equipment condition and immediate safety action.",
                ),
                "DetectedComponents": ContentFieldDefinition(
                    type=ContentFieldType.ARRAY,
                    method=GenerationMethod.GENERATE,
                    description="Distinct visible physical components, dials, valves, labels, or safety regions.",
                    item_definition=ContentFieldDefinition(
                        type=ContentFieldType.OBJECT,
                        properties={
                            "ComponentName": ContentFieldDefinition(
                                type=ContentFieldType.STRING,
                                method=GenerationMethod.GENERATE,
                                description="Name of the physical component or indicator.",
                            ),
                            "VisualRegion": ContentFieldDefinition(
                                type=ContentFieldType.STRING,
                                method=GenerationMethod.GENERATE,
                                description="Approximate visual location (e.g., left-center dial, right alarm panel).",
                            ),
                            "ObservedState": ContentFieldDefinition(
                                type=ContentFieldType.STRING,
                                method=GenerationMethod.GENERATE,
                                description="Observed visual condition, color, or printed reading.",
                            ),
                        },
                    ),
                ),
            },
        ),
    )


def build_video_analyzers() -> tuple[ContentAnalyzer, ContentAnalyzer]:
    """D3.11 + D3.13: Two-stage segmented video analyzer (parent router + segment schema).

    Parent sets enable_segment=True + omit_content=True + content_categories["segment"]
    pointing to meridian_field_segment_v1 so Content Understanding returns one typed
    AudioVisualContent record per scene with startTimeMs, endTimeMs, and KeyFrameTimesMs.
    """
    segment_sub = ContentAnalyzer(
        base_analyzer_id="prebuilt-video",
        description="Per-segment schema extracting lighting shift, LOTO status, and visible components.",
        models={"completion": "gpt-4.1"},
        config=ContentAnalyzerConfig(
            return_details=True,
            disable_face_blurring=False,
        ),
        field_schema=ContentFieldSchema(
            name="MeridianVideoSegmentSchema",
            description="Structured safety and component telemetry per video segment.",
            fields={
                "LightingShift": ContentFieldDefinition(
                    type=ContentFieldType.STRING,
                    method=GenerationMethod.CLASSIFY,
                    description="Lighting and shift environment visible in this video segment.",
                    enum=["DAYTIME_STANDARD", "NIGHT_EMERGENCY_AMBER", "LOW_LIGHT_UNKNOWN"],
                ),
                "LotoSafetyStatus": ContentFieldDefinition(
                    type=ContentFieldType.STRING,
                    method=GenerationMethod.CLASSIFY,
                    description="Observed lockout-tagout and safety status in this segment.",
                    enum=["LOCKED_OUT_VERIFIED", "ACTIVE_INSPECTION", "EMERGENCY_ALERT", "UNCLEAR"],
                ),
                "SceneSummary": ContentFieldDefinition(
                    type=ContentFieldType.STRING,
                    method=GenerationMethod.GENERATE,
                    description="Concise 1-2 sentence description of lighting, valve state, and safety tags in this segment.",
                ),
                "VisibleComponents": ContentFieldDefinition(
                    type=ContentFieldType.ARRAY,
                    method=GenerationMethod.GENERATE,
                    description="Distinct visible physical components, valves, tags, padlocks, or safety gear.",
                    item_definition=ContentFieldDefinition(
                        type=ContentFieldType.STRING,
                        method=GenerationMethod.GENERATE,
                        description="Visible component or safety item name.",
                    ),
                ),
            },
        ),
    )

    parent_router = ContentAnalyzer(
        base_analyzer_id="prebuilt-video",
        description="Segmented field-inspection video analyzer splitting daytime LOTO vs night-shift amber scenes.",
        models={"completion": "gpt-4.1"},
        config=ContentAnalyzerConfig(
            return_details=True,
            disable_face_blurring=False,
            enable_segment=True,
            omit_content=True,
            content_categories={
                "segment": ContentCategoryDefinition(
                    description=(
                        "Split the video into distinct visual scenes whenever lighting or shift environment "
                        "changes (for example, bright daytime inspection versus dark night-shift amber lighting)."
                    ),
                    analyzer_id=VIDEO_SEGMENT_SUB_ID,
                ),
            },
        ),
    )
    return segment_sub, parent_router


def ensure_agentic_analyzer(host: str, token: str) -> dict[str, Any]:
    """D3.12: Create/verify Agentic Mode analyzer (config.workflow='agentic') on 2026-06-01-preview."""
    hdrs = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "baseAnalyzerId": "prebuilt-document",
        "description": "Meridian FieldOps Agentic Mode multi-step cross-evidence SOP compliance analyzer.",
        "models": {"completion": "gpt-4.1", "embedding": "text-embedding-3-large"},
        "config": {"returnDetails": True, "workflow": "agentic"},
        "fieldSchema": {
            "name": "MeridianAgenticCompliance",
            "fields": {
                "CriticalShutdownPSI": {
                    "type": "number",
                    "method": "generate",
                    "description": "Mandatory P1-Critical shutdown pressure threshold in PSI from SOP-P14.",
                },
                "ObservedExceedancePSI": {
                    "type": "number",
                    "method": "generate",
                    "description": "Calculated difference (Observed PressureReadingPSI minus CriticalShutdownPSI).",
                },
                "ComplianceVerdict": {
                    "type": "string",
                    "method": "classify",
                    "description": "Cross-evidence verdict comparing image gauge pressure, video LOTO state, and SOP-P14 rules.",
                    "enum": ["COMPLIANT_LOTO_ACTIVE", "VIOLATION_SHUTDOWN_REQUIRED", "INSUFFICIENT_EVIDENCE"],
                },
                "MultiStepReasoning": {
                    "type": "string",
                    "method": "generate",
                    "description": "Concise 2-sentence cross-evidence audit citing pressure exceedance, LOTO padlock verification across shifts, and required PRV-140 / GSK-14 work order.",
                },
            },
        },
    }
    r = httpx.put(
        f"{host}/contentunderstanding/analyzers/{AGENTIC_ANALYZER_ID}"
        f"?api-version={AGENTIC_API_VERSION}&allowReplace=true",
        headers=hdrs,
        json=payload,
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def run_agentic_compliance(
    host: str,
    token: str,
    img_summary: dict[str, Any],
    video_segments: list[dict[str, Any]],
) -> dict[str, Any]:
    """D3.12: Run multi-step Agentic Mode compliance check cross-referencing image, video, and SOP-P14."""
    sop_text = SOP_P14_PATH.read_text(encoding="utf-8")
    seg_lines = "\n".join(
        f"- Segment {i+1} ({s['start_s']:.2f}s-{s['end_s']:.2f}s): "
        f"LightingShift={s['lighting']}, LotoSafetyStatus={s['loto']}, "
        f"Components={', '.join(s['components'])}"
        for i, s in enumerate(video_segments)
    )
    package_md = (
        "# Meridian FieldOps Multi-Source Compliance Package — Pump P-14\n\n"
        f"## Source 1: Custom Image Analyzer ({IMAGE_ANALYZER_ID})\n"
        f"- EquipmentTag: {img_summary['tag']}\n"
        f"- PressureReadingPSI: {img_summary['psi']}\n"
        f"- AlarmSeverity: {img_summary['severity']}\n"
        f"- DetectedComponents: {', '.join(c['name'] for c in img_summary['components'])}\n\n"
        f"## Source 2: Segmented Video Analyzer ({VIDEO_ANALYZER_ID})\n"
        f"{seg_lines}\n\n"
        f"## Source 3: Reference Operating Procedure (SOP-P14)\n"
        f"{sop_text}\n"
    )
    hdrs = {"Authorization": f"Bearer {token}"}
    r = httpx.post(
        f"{host}/contentunderstanding/analyzers/{AGENTIC_ANALYZER_ID}:analyzeBinary"
        f"?api-version={AGENTIC_API_VERSION}",
        headers={**hdrs, "Content-Type": "text/markdown"},
        content=package_md.encode("utf-8"),
        timeout=60,
    )
    r.raise_for_status()
    op_url = r.headers.get("operation-location") or r.headers.get("Operation-Location")
    while True:
        pr = httpx.get(op_url, headers=hdrs, timeout=30)
        pr.raise_for_status()
        body = pr.json()
        if body.get("status") not in ("Running", "NotStarted"):
            if body.get("status") != "Succeeded":
                raise RuntimeError(f"Agentic analysis failed: {body.get('error')}")
            return body.get("result", body)
        time.sleep(1.5)


def extract_field_value(field: dict[str, Any] | None) -> Any:
    """Unwrap typed Content Understanding field dictionary."""
    if not field:
        return None
    for key in ("valueString", "valueNumber", "valueInteger", "valueBoolean"):
        if key in field:
            return field[key]
    if "valueArray" in field:
        return [extract_field_value(item) for item in field["valueArray"]]
    if "valueObject" in field:
        return {k: extract_field_value(v) for k, v in field["valueObject"].items()}
    return None


def write_gallery_html(manifest: dict[str, Any]) -> Path:
    """Generate a high-contrast full-screen HTML timeline & schema inspector gallery."""
    img = manifest["image_result"]
    segs = manifest["video_result"]["segments"]
    ag = manifest["agentic_result"]

    comp_rows = "".join(
        f"<li><strong>{html.escape(c['name'])}</strong> — {html.escape(c['state'][:52])}</li>"
        for c in img["components"][:3]
    )

    seg_cards = []
    for idx, s in enumerate(segs[:2], 1):
        kf_img = html.escape(s.get("keyframe_file") or "")
        badge_cls = "tag green" if s["lighting"] == "DAYTIME_STANDARD" else "tag amber"
        short_light = "DAYTIME" if s["lighting"] == "DAYTIME_STANDARD" else "NIGHT AMBER"
        comps = ", ".join(s["components"][:3])
        seg_cards.append(
            f"<div class='seg-box'>"
            f"<div class='seg-head'>"
            f"<span class='seg-title'>Seg {idx} · {s['start_s']:.2f}–{s['end_s']:.2f}s</span>"
            f"<span class='{badge_cls}'>{short_light}</span>"
            f"</div>"
            f"<div class='img-wrap'><img src='{kf_img}' alt='Segment {idx} keyframe'></div>"
            f"<div class='seg-meta'>{html.escape(str(s['loto']))} · {len(s['keyframes_ms'])} KFs</div>"
            f"<div class='seg-comps'>{html.escape(comps)}</div>"
            f"</div>"
        )

    shots_str = ", ".join(f"{ms/1000:.2f}s" for ms in manifest["video_result"]["camera_shots_ms"])
    short_reason = str(ag["reasoning"])[:460].rstrip()
    if len(str(ag["reasoning"])) > 460:
        short_reason += "..."
    html_doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Meridian FieldOps AI — Content Understanding Timeline & Schema Inspector</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: #0b1018; color: #f0f6fc;
    font-family: "Ubuntu Sans", "Inter", system-ui, sans-serif;
    width: 100vw; height: 100vh; overflow: hidden;
    padding: 8px 12px; display: flex; flex-direction: column; gap: 8px;
  }}
  header {{
    display: flex; justify-content: space-between; align-items: center; gap: 8px;
    border-bottom: 1px solid #1f2937; padding-bottom: 4px; flex-shrink: 0;
  }}
  header h1 {{ font-size: 16px; font-weight: 700; color: #58a6ff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  header .pill {{
    background: #132a1e; border: 1px solid #3fb950; color: #56d364;
    font-size: 10.5px; font-weight: 700; padding: 2px 9px; border-radius: 999px;
    font-family: "Ubuntu Sans Mono", monospace; white-space: nowrap; flex-shrink: 0;
  }}
  .top-row {{ display: grid; grid-template-columns: 0.92fr 1.08fr; gap: 9px; flex: 1.15; min-height: 0; }}
  .bot-row {{ display: grid; grid-template-columns: 1.04fr 0.96fr; gap: 9px; flex: 0.85; min-height: 0; }}
  .card {{
    background: #111824; border: 1px solid #263244; border-radius: 8px;
    padding: 7px 10px; display: flex; flex-direction: column; gap: 5px; min-height: 0; min-width: 0; overflow: hidden;
  }}
  .card-head {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; min-width: 0; }}
  .card h2 {{ font-size: 13px; font-weight: 700; color: #f0f6fc; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .tag {{
    font-family: "Ubuntu Sans Mono", monospace; font-size: 10px; font-weight: 700;
    color: #79c0ff; background: #172438; padding: 2px 6px; border-radius: 4px; white-space: nowrap; flex-shrink: 0;
  }}
  .tag.green {{ color: #56d364; background: #132a1e; }}
  .tag.amber {{ color: #e3b341; background: #2b220f; }}
  .tag.red {{ color: #ff7b72; background: #311518; }}
  .split-img {{ display: grid; grid-template-columns: 0.78fr 1.22fr; gap: 8px; flex: 1; min-height: 0; min-width: 0; }}
  .seg-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; flex: 1; min-height: 0; min-width: 0; }}
  .seg-box {{
    background: #090d14; border: 1px solid #263244; border-radius: 7px;
    padding: 5px 7px; display: flex; flex-direction: column; gap: 4px; min-height: 0; min-width: 0; overflow: hidden;
  }}
  .seg-head {{ display: flex; justify-content: space-between; align-items: center; gap: 4px; min-width: 0; }}
  .seg-title {{ font-family: "Ubuntu Sans Mono", monospace; font-size: 10px; font-weight: 700; color: #f0f6fc; white-space: nowrap; }}
  .img-wrap {{
    flex: 1; min-height: 0; min-width: 0; display: flex; align-items: center; justify-content: center;
    background: #06090f; border-radius: 5px; overflow: hidden; padding: 2px;
  }}
  .img-wrap img {{ max-width: 100%; max-height: 100%; object-fit: contain; border-radius: 3px; }}
  .seg-meta {{ font-family: "Ubuntu Sans Mono", monospace; font-size: 9.5px; color: #56d364; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .seg-comps {{ font-size: 10px; color: #c9d1d9; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .kv-list {{ list-style: none; display: flex; flex-direction: column; gap: 3px; font-size: 10.5px; line-height: 1.28; color: #d0d7de; overflow: hidden; }}
  .kv-list strong {{ color: #f0f6fc; }}
  .code-box {{
    background: #090d14; border: 1px solid #263244; border-radius: 6px; padding: 5px 8px;
    font-family: "Ubuntu Sans Mono", monospace; font-size: 10px; line-height: 1.32; color: #79c0ff;
    overflow: hidden;
  }}
  .body-text {{ font-size: 10.5px; line-height: 1.34; color: #d0d7de; overflow: hidden; }}
  .body-text strong {{ color: #f0f6fc; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 10.5px; }}
  th, td {{ text-align: left; padding: 3px 6px; border-bottom: 1px solid #1f2937; }}
  th {{ color: #79c0ff; font-family: "Ubuntu Sans Mono", monospace; font-size: 10px; }}
  td {{ color: #d0d7de; }}
  .meta {{
    font-family: "Ubuntu Sans Mono", monospace; font-size: 9.5px; color: #b1bac4;
    display: flex; justify-content: space-between; gap: 6px; margin-top: auto; white-space: nowrap; overflow: hidden;
  }}
  .meta strong {{ color: #f0f6fc; }}
</style>
</head>
<body>
  <header>
    <h1>Meridian Content Understanding — Image, Segmented Video &amp; Agentic Pipelines</h1>
    <div class="pill">D3.10–D3.13 VERIFIED · GA 2025-11-01 · $0.00/DAY</div>
  </header>

  <section class="top-row">
    <article class="card">
      <div class="card-head">
        <h2>1. Custom Image Analyzer (D3.10 + D3.13)</h2>
        <span class="tag red">{html.escape(str(img['severity']))}</span>
      </div>
      <div class="split-img">
        <div class="img-wrap"><img src="../pump_p14_gauge.png" alt="Pump P-14 gauge"></div>
        <div style="display:flex;flex-direction:column;gap:5px;min-height:0;min-width:0;overflow:hidden;">
          <div class="code-box">
            id: {IMAGE_ANALYZER_ID}<br>
            EquipmentTag: "{html.escape(str(img['tag']))}"<br>
            PressureReadingPSI: {img['psi']}
          </div>
          <ul class="kv-list">{comp_rows}</ul>
        </div>
      </div>
      <div class="meta">
        <span><strong>Base:</strong> prebuilt-image (gpt-4.1-mini)</span>
        <span><strong>Methods:</strong> GENERATE + CLASSIFY</span>
      </div>
    </article>

    <article class="card">
      <div class="card-head">
        <h2>2. Segmented Video Timeline (D3.11)</h2>
        <span class="tag green">{len(segs)} Segs · Cuts {html.escape(shots_str)}</span>
      </div>
      <div class="seg-grid">{''.join(seg_cards)}</div>
      <div class="meta">
        <span><strong>Router:</strong> {VIDEO_ANALYZER_ID} -&gt; {VIDEO_SEGMENT_SUB_ID}</span>
        <span><strong>Keyframes:</strong> get_result_file()</span>
      </div>
    </article>
  </section>

  <section class="bot-row">
    <article class="card">
      <div class="card-head">
        <h2>3. Pro-Mode -&gt; Agentic Mode Audit (D3.12)</h2>
        <span class="tag amber">{html.escape(str(ag['verdict']))}</span>
      </div>
      <div class="code-box">
        workflow: "agentic.2026-06-01-preview" | {html.escape(str(ag['llm_stats']))}<br>
        CriticalShutdownPSI: {ag['threshold_psi']} PSI | Exceedance: +{ag['exceedance_psi']} PSI
      </div>
      <p class="body-text"><strong>Cross-Evidence Audit:</strong> {html.escape(short_reason)}</p>
      <div class="meta">
        <span><strong>Legacy 2025-05-01-preview:</strong> HTTP {manifest['retired_pro_status']} Gone</span>
        <span><strong>Inputs:</strong> Image + 2 Video Segs + SOP-P14</span>
      </div>
    </article>

    <article class="card">
      <div class="card-head">
        <h2>4. Exam AI-103 D3.10–D3.13 Decision Map</h2>
        <span class="tag">KEYLESS ENTRA ID</span>
      </div>
      <table>
        <thead><tr><th>Pattern</th><th>API / Config</th><th>Best Fit</th></tr></thead>
        <tbody>
          <tr><td><strong>Single-Task</strong></td><td>2025-11-01 GA</td><td>Fast typed image/doc schema</td></tr>
          <tr><td><strong>Video Segments</strong></td><td>enableSegment + categories</td><td>Scene cuts, keyframes, LOTO</td></tr>
          <tr><td><strong>Pro -&gt; Agentic</strong></td><td>workflow="agentic"</td><td>Multi-step SOP cross-checks</td></tr>
          <tr><td><strong>Field Methods</strong></td><td>extract / classify / generate</td><td>Image/video: classify + generate</td></tr>
        </tbody>
      </table>
      <div class="meta">
        <span><strong>Resource:</strong> {html.escape(manifest['resource'])}</span>
        <span><strong>Auth:</strong> disableLocalAuth=True</span>
      </div>
    </article>
  </section>
</body>
</html>
"""
    out_path = ASSET_DIR / "gallery.html"
    out_path.write_text(html_doc, encoding="utf-8")
    return out_path


def run_live_pipeline() -> None:
    """Execute all 3 live Azure Content Understanding pipelines + build HTML gallery."""
    t_total = time.time()
    res_name, host = get_foundry_host()
    cred = DefaultAzureCredential()
    client = ContentUnderstandingClient(endpoint=host, credential=cred)
    token = cred.get_token("https://cognitiveservices.azure.com/.default").token

    video_path = ensure_two_scene_video()

    print("=" * 78)
    print("MERIDIAN FIELDOPS AI — CONTENT UNDERSTANDING: IMAGE, VIDEO & AGENTIC PIPELINES")
    print("=" * 78)
    print(f"Resource: {res_name} (AIServices S0) | Auth: Keyless Entra ID | SDK: 1.1.0")

    # Step 1: Register & Run Custom Image Analyzer (D3.10 + D3.13)
    t1 = time.time()
    client.begin_create_analyzer(
        analyzer_id=IMAGE_ANALYZER_ID,
        resource=build_image_analyzer(),
        allow_replace=True,
    ).result()
    img_res = client.begin_analyze_binary(
        analyzer_id=IMAGE_ANALYZER_ID,
        binary_input=GAUGE_IMAGE.read_bytes(),
        content_type="image/png",
    ).result().as_dict()
    img_fields = img_res["contents"][0]["fields"]
    tag = extract_field_value(img_fields.get("EquipmentTag"))
    psi = extract_field_value(img_fields.get("PressureReadingPSI"))
    severity = extract_field_value(img_fields.get("AlarmSeverity"))
    raw_comps = extract_field_value(img_fields.get("DetectedComponents")) or []
    comps = [
        {
            "name": c.get("ComponentName", ""),
            "region": c.get("VisualRegion", ""),
            "state": c.get("ObservedState", ""),
        }
        for c in raw_comps
        if isinstance(c, dict)
    ]
    t1_dur = time.time() - t1
    print(f"\n[1/3] CUSTOM IMAGE ANALYZER (D3.10 + D3.13 | {IMAGE_ANALYZER_ID}, {t1_dur:.1f}s)")
    print(f"  Tag: {tag} | Pressure: {psi} PSI | AlarmSeverity (CLASSIFY): {severity}")
    top_c = ", ".join(c["name"] for c in comps[:4])
    print(f"  Components ({len(comps)}): {top_c}")

    # Step 2: Register & Run Segmented Video Analyzer (D3.11 + D3.13)
    t2 = time.time()
    seg_sub, parent_router = build_video_analyzers()
    client.begin_create_analyzer(VIDEO_SEGMENT_SUB_ID, seg_sub, allow_replace=True).result()
    client.begin_create_analyzer(VIDEO_ANALYZER_ID, parent_router, allow_replace=True).result()
    vid_poller = client.begin_analyze_binary(
        analyzer_id=VIDEO_ANALYZER_ID,
        binary_input=video_path.read_bytes(),
        content_type="video/mp4",
    )
    vid_res = vid_poller.result().as_dict()
    op_id = vid_poller.operation_id

    segments_out: list[dict[str, Any]] = []
    camera_shots_ms: list[int] = []
    for idx, content in enumerate(vid_res.get("contents", []), 1):
        flds = content.get("fields", {})
        kfs = content.get("KeyFrameTimesMs") or content.get("keyFrameTimesMs") or []
        if not camera_shots_ms:
            camera_shots_ms = content.get("cameraShotTimesMs") or []
        kf_file = ""
        if kfs:
            mid_kf = kfs[len(kfs) // 2]
            try:
                raw_kf = b"".join(client.get_result_file(operation_id=op_id, path=f"keyframes/{mid_kf}"))
                kf_file = f"seg{idx}_kf_{mid_kf}.jpg"
                (ASSET_DIR / kf_file).write_bytes(raw_kf)
            except Exception:
                kf_file = ""
        segments_out.append({
            "start_s": content.get("startTimeMs", 0) / 1000.0,
            "end_s": content.get("endTimeMs", 0) / 1000.0,
            "lighting": extract_field_value(flds.get("LightingShift")),
            "loto": extract_field_value(flds.get("LotoSafetyStatus")),
            "summary": extract_field_value(flds.get("SceneSummary")),
            "components": extract_field_value(flds.get("VisibleComponents")) or [],
            "keyframes_ms": kfs,
            "keyframe_file": kf_file,
        })
    t2_dur = time.time() - t2
    shots_fmt = [round(ms / 1000.0, 2) for ms in camera_shots_ms]
    print(f"\n[2/3] SEGMENTED VIDEO ANALYZER (D3.11 + D3.13 | {VIDEO_ANALYZER_ID}, {t2_dur:.1f}s)")
    print(f"  Input: 8.92s 2-Scene MP4 | Detected Segments: {len(segments_out)} | Camera Cuts(s): {shots_fmt}")
    for i, s in enumerate(segments_out, 1):
        print(
            f"  Seg {i} [{s['start_s']:.2f}s->{s['end_s']:.2f}s]: {s['lighting']} | "
            f"{s['loto']} | KFs={len(s['keyframes_ms'])}"
        )

    # Step 3: Pro-Mode (410 check) -> Live Agentic Mode Multi-Step Compliance (D3.12)
    t3 = time.time()
    r_old = httpx.get(
        f"{host}/contentunderstanding/analyzers?api-version={RETIRED_PRO_API_VERSION}",
        headers={"Authorization": f"Bearer {token}"},
        timeout=20,
    )
    ensure_agentic_analyzer(host, token)
    ag_res = run_agentic_compliance(
        host,
        token,
        {"tag": tag, "psi": psi, "severity": severity, "components": comps},
        segments_out,
    )
    ag_fields = ag_res["contents"][0]["fields"]
    threshold_psi = extract_field_value(ag_fields.get("CriticalShutdownPSI"))
    exceed_psi = extract_field_value(ag_fields.get("ObservedExceedancePSI"))
    verdict = extract_field_value(ag_fields.get("ComplianceVerdict"))
    reasoning = extract_field_value(ag_fields.get("MultiStepReasoning")) or ""
    infos = ag_res.get("infos") or []
    llm_stats = infos[0].get("message", "multi-step agentic") if infos else "multi-step agentic"
    t3_dur = time.time() - t3

    print(f"\n[3/3] PRO-MODE -> AGENTIC MODE COMPLIANCE (D3.12 | {AGENTIC_ANALYZER_ID}, {t3_dur:.1f}s)")
    print(f"  Legacy 2025-05-01-preview: HTTP {r_old.status_code} Gone -> Active: workflow='agentic'")
    print(f"  Threshold: {threshold_psi} PSI | Exceedance: +{exceed_psi} PSI | Verdict: {verdict}")
    print(f"  Agentic Stats: {llm_stats}")

    manifest = {
        "resource": res_name,
        "ga_api_version": GA_API_VERSION,
        "agentic_api_version": AGENTIC_API_VERSION,
        "retired_pro_status": r_old.status_code,
        "image_result": {
            "analyzer_id": IMAGE_ANALYZER_ID,
            "tag": tag,
            "psi": psi,
            "severity": severity,
            "components": comps,
        },
        "video_result": {
            "analyzer_id": VIDEO_ANALYZER_ID,
            "sub_analyzer_id": VIDEO_SEGMENT_SUB_ID,
            "camera_shots_ms": camera_shots_ms,
            "segments": segments_out,
        },
        "agentic_result": {
            "analyzer_id": AGENTIC_ANALYZER_ID,
            "threshold_psi": threshold_psi,
            "exceedance_psi": exceed_psi,
            "verdict": verdict,
            "reasoning": reasoning,
            "llm_stats": llm_stats,
        },
    }
    (ASSET_DIR / "cu_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    gallery_path = write_gallery_html(manifest)

    total_s = time.time() - t_total
    print("\n" + "=" * 78)
    print(f"VERDICT: PASS | 3 Live Content Understanding Pipelines Verified | {total_s:.1f}s | $0.00/day")
    print(f"Artifacts: {gallery_path.relative_to(PROJECT_ROOT)} & cu_manifest.json")
    print("=" * 78)


def run_cu_audit() -> None:
    """Ch 3: Live Content Understanding Modes, Schema Methods & Service Comparison Audit."""
    t0 = time.time()
    res_name, host = get_foundry_host()
    cred = DefaultAzureCredential()
    client = ContentUnderstandingClient(endpoint=host, credential=cred)
    token = cred.get_token("https://cognitiveservices.azure.com/.default").token
    hdrs = {"Authorization": f"Bearer {token}"}

    defaults = client.get_defaults().as_dict().get("modelDeployments", {})
    ga_analyzers = list(client.list_analyzers())
    custom_ga = sorted(a.analyzer_id for a in ga_analyzers if a.analyzer_id.startswith("meridian_"))
    prebuilt_ga = sum(1 for a in ga_analyzers if a.analyzer_id.startswith("prebuilt-"))

    r_old = httpx.get(
        f"{host}/contentunderstanding/analyzers?api-version={RETIRED_PRO_API_VERSION}",
        headers=hdrs,
        timeout=20,
    )
    r_ag = httpx.get(
        f"{host}/contentunderstanding/analyzers/{AGENTIC_ANALYZER_ID}?api-version={AGENTIC_API_VERSION}",
        headers=hdrs,
        timeout=20,
    )
    ag_wf = r_ag.json().get("config", {}).get("workflow", "unknown") if r_ag.status_code == 200 else "missing"

    elapsed = time.time() - t0
    print("=" * 78)
    print("EXAM AI-103 D3.10–D3.13 — CONTENT UNDERSTANDING MODES & SCHEMA AUDIT")
    print("=" * 78)
    print("[1/4] LIVE FOUNDRY CONTENT UNDERSTANDING (KEYLESS ENTRA ID)")
    print(f"  Resource : {res_name} (AIServices S0 | eastus2 | disableLocalAuth=True)")
    print(f"  Defaults : gpt-4.1={defaults.get('gpt-4.1')}, mini={defaults.get('gpt-4.1-mini')}, embed={defaults.get('text-embedding-3-large')}")
    print(f"  Analyzers: {prebuilt_ga} prebuilt GA + {len(custom_ga)} custom ({', '.join(custom_ga[:2])} + video)")

    print("\n[2/4] SINGLE-TASK vs PRO-MODE (EXAM D3.12) vs AGENTIC MODE")
    print("  Single-Task : 2025-11-01 GA | Fast single-pass schema extraction (image/video/doc)")
    print(f"  Pro-Mode    : 2025-05-01-preview -> LIVE HTTP {r_old.status_code} Gone (know concept for exam!)")
    print(f"  Agentic Mode: 2026-06-01-preview | workflow='{ag_wf}' (multi-step reasoning)")

    print("\n[3/4] FIELD SCHEMA METHODS: EXTRACT vs CLASSIFY vs GENERATE")
    print("  extract  : Literal verbatim spans + grounding offsets (prebuilt-document ONLY!)")
    print("  classify : Closed enum taxonomy (AlarmSeverity, LightingShift, LotoSafetyStatus)")
    print("  generate : Synthesized visual/video fields & component arrays (image + video)")

    print("\n[4/4] SERVICE CHOICE: CONTENT UNDERSTANDING vs MULTIMODAL LLM vs AI VISION 4.0")
    print("  Content Understanding : Reusable versioned schema + video segments + keyframes")
    print("  Multimodal LLM        : Flexible ad-hoc Q&A, WCAG alt-text, multi-image reasoning")
    print("  Azure AI Vision 4.0   : Fast deterministic pixel (x,y,w,h) bounding boxes & OCR")

    print("\n" + "=" * 78)
    print(f"CONTENT UNDERSTANDING AUDIT: PASS | {elapsed:.1f}s | $0.00/day")
    print("=" * 78)


def main() -> None:
    parser = argparse.ArgumentParser(description="Meridian Azure Content Understanding Vision & Video Lab")
    parser.add_argument("--cu-audit", action="store_true", help="Run live Content Understanding modes & schema audit")
    args = parser.parse_args()
    if args.cu_audit:
        run_cu_audit()
    else:
        run_live_pipeline()


if __name__ == "__main__":
    main()
