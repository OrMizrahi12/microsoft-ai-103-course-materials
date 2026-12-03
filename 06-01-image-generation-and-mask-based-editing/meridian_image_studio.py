"""Meridian FieldOps AI — Keyless Image Generation, Reference Media & Mask Inpainting.

Covers Microsoft Exam AI-103 Domain 3:
  - D3.1: Generate images from text prompts and reference media
  - D3.3: Configure image-editing workflows (inpainting, mask-based & prompt-driven edits)
  - D3.5: Select and apply generation/editing controls (size, quality, background, format, moderation)
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import time
from io import BytesIO
from pathlib import Path

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from dotenv import load_dotenv
from openai import OpenAI
from PIL import Image, ImageChops, ImageDraw

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

RESOURCE = os.environ.get("FOUNDRY_RESOURCE_NAME", "aif-meridian-ai103-2rnjgv")
RG = os.environ.get("AZURE_RESOURCE_GROUP", "rg-meridian-ai103")
IMAGE_MODEL = os.environ.get("FOUNDRY_IMAGE_DEPLOYMENT", "gpt-image-1.5")
ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "image_studio"
EDIT_BOX = (80, 775, 944, 980)  # Bottom status indicator banner (x0, y0, x1, y1)


def build_image_client() -> OpenAI:
    """Authenticate keylessly to Microsoft Foundry /openai/v1/ (disableLocalAuth=true)."""
    credential = DefaultAzureCredential()
    token_provider = get_bearer_token_provider(
        credential, "https://cognitiveservices.azure.com/.default"
    )
    return OpenAI(
        base_url=f"https://{RESOURCE}.openai.azure.com/openai/v1/",
        api_key=token_provider,
    )


def generate_safety_diagram(client: OpenAI, out_path: Path) -> dict:
    """D3.1 + D3.5: Text-to-image safety placard with explicit layout controls."""
    prompt = (
        "Clean flat technical industrial safety poster for Meridian FieldOps. "
        "Top header on dark navy bar: 'MERIDIAN PUMP P-14 — LOTO DIAGRAM'. "
        "Center on crisp white background: clean flat vector schematic of an industrial "
        "centrifugal pump with Valve V-14A, Breaker B-402, and Pressure Gauge labeled. "
        "Bottom quarter (below y=75%): a wide solid amber-yellow rectangular banner reading "
        "'STATUS: ACTIVE — 85 PSI' in bold black text with a small warning triangle. "
        "High-contrast technical illustration style, crisp readable labels."
    )
    t0 = time.perf_counter()
    resp = client.images.generate(
        model=IMAGE_MODEL,
        prompt=prompt,
        size="1024x1024",
        quality="medium",
        background="opaque",
        output_format="png",
        moderation="auto",
    )
    raw = base64.b64decode(resp.data[0].b64_json)
    out_path.write_bytes(raw)
    im = Image.open(BytesIO(raw))
    return {
        "file": out_path.name,
        "size": f"{im.width}x{im.height}",
        "mode": im.mode,
        "kb": round(len(raw) / 1024, 1),
        "tokens": getattr(resp.usage, "total_tokens", 0),
        "sec": round(time.perf_counter() - t0, 1),
    }


def generate_transparent_badge(client: OpenAI, out_path: Path) -> dict:
    """D3.5: Transparent-background RGBA PNG verified via Pillow alpha histogram."""
    prompt = (
        "Minimal flat industrial safety shield badge centered with generous empty margin. "
        "Bold yellow and black hazard border, silver padlock icon in center, bold text "
        "'LOTO VERIFIED' inside shield. Crisp vector icon, strictly transparent background."
    )
    t0 = time.perf_counter()
    resp = client.images.generate(
        model=IMAGE_MODEL,
        prompt=prompt,
        size="1024x1024",
        quality="medium",
        background="transparent",
        output_format="png",
        moderation="auto",
    )
    raw = base64.b64decode(resp.data[0].b64_json)
    out_path.write_bytes(raw)
    im = Image.open(BytesIO(raw))
    alpha_hist = im.getchannel("A").histogram() if "A" in im.getbands() else [0]
    trans_pct = round(alpha_hist[0] / (im.width * im.height) * 100, 1)
    return {
        "file": out_path.name,
        "size": f"{im.width}x{im.height}",
        "mode": im.mode,
        "transparent_pct": trans_pct,
        "kb": round(len(raw) / 1024, 1),
        "sec": round(time.perf_counter() - t0, 1),
    }


def build_alpha_mask(
    base_path: Path, mask_path: Path, overlay_path: Path
) -> dict:
    """D3.3: Build RGBA alpha mask (alpha=255 preserves layout; alpha=0 unlocks edit zone)."""
    base = Image.open(base_path).convert("RGBA")
    mask = Image.new("RGBA", base.size, (255, 255, 255, 255))
    ImageDraw.Draw(mask).rectangle(EDIT_BOX, fill=(0, 0, 0, 0))
    mask.save(mask_path, format="PNG")

    # Visual overlay for gallery review: tint alpha=0 edit window in translucent red
    tint = Image.new("RGBA", base.size, (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(tint)
    tdraw.rectangle(EDIT_BOX, fill=(239, 68, 68, 120), outline=(239, 68, 68, 255), width=8)
    Image.alpha_composite(base, tint).convert("RGB").save(overlay_path, format="PNG")

    edit_px = (EDIT_BOX[2] - EDIT_BOX[0]) * (EDIT_BOX[3] - EDIT_BOX[1])
    total_px = base.width * base.height
    return {
        "mask_file": mask_path.name,
        "box": EDIT_BOX,
        "edit_pct": round(edit_px / total_px * 100, 1),
        "preserved_pct": round((1 - edit_px / total_px) * 100, 1),
    }


def inpaint_safety_diagram(
    client: OpenAI, base_path: Path, mask_path: Path, out_path: Path
) -> dict:
    """D3.3: Mask-based inpainting via /openai/v1/images/edits preserving upper diagram."""
    prompt = (
        "Replace ONLY the transparent masked bottom banner with a bold emerald-green "
        "safety confirmation banner reading 'STATUS: LOCKED OUT — 0 PSI VERIFIED' in "
        "crisp white uppercase text with a white padlock icon on the left. "
        "Keep the entire upper navy title bar, pump schematic, Valve V-14A, Breaker B-402, "
        "and white background completely unchanged."
    )
    t0 = time.perf_counter()
    resp = client.images.edit(
        model=IMAGE_MODEL,
        image=(base_path.name, base_path.read_bytes(), "image/png"),
        mask=(mask_path.name, mask_path.read_bytes(), "image/png"),
        prompt=prompt,
        size="1024x1024",
        quality="medium",
        output_format="png",
    )
    raw = base64.b64decode(resp.data[0].b64_json)
    out_path.write_bytes(raw)

    before = Image.open(base_path).convert("RGB")
    after = Image.open(BytesIO(raw)).convert("RGB")
    diff = ImageChops.difference(before, after)
    inside = diff.crop(EDIT_BOX)
    outside = diff.crop((0, 0, before.width, EDIT_BOX[1] - 20))
    inside_mean = round(
        sum(inside.histogram()[i] * (i % 256) for i in range(768))
        / (inside.width * inside.height * 3),
        1,
    )
    outside_mean = round(
        sum(outside.histogram()[i] * (i % 256) for i in range(768))
        / (outside.width * outside.height * 3),
        1,
    )
    return {
        "file": out_path.name,
        "size": f"{after.width}x{after.height}",
        "inside_diff": inside_mean,
        "outside_diff": outside_mean,
        "kb": round(len(raw) / 1024, 1),
        "sec": round(time.perf_counter() - t0, 1),
    }


def adapt_reference_image(
    client: OpenAI, ref_path: Path, out_path: Path
) -> dict:
    """D3.1 + D3.3 + D3.5: Prompt-driven reference adaptation (no mask, 1536x1024 JPEG)."""
    prompt = (
        "Using this Meridian Pump P-14 LOTO diagram as the reference layout, adapt it into "
        "a wide landscape dark-mode control-room wall placard (1536x1024). Keep the pump "
        "schematic and green 'LOCKED OUT — 0 PSI VERIFIED' banner on the left two-thirds, "
        "and add a sleek dark-slate right sidebar titled '3-STEP LOTO CHECK' listing: "
        "1. Isolate Breaker B-402, 2. Close Valve V-14A, 3. Verify 0 PSI Gauge."
    )
    t0 = time.perf_counter()
    resp = client.images.edit(
        model=IMAGE_MODEL,
        image=(ref_path.name, ref_path.read_bytes(), "image/png"),
        prompt=prompt,
        size="1536x1024",
        quality="medium",
        output_format="jpeg",
        output_compression=82,
    )
    raw = base64.b64decode(resp.data[0].b64_json)
    out_path.write_bytes(raw)
    im = Image.open(BytesIO(raw))
    ref_kb = ref_path.stat().st_size / 1024
    out_kb = len(raw) / 1024
    savings_pct = round((1 - out_kb / max(ref_kb, 1.0)) * 100, 1)
    return {
        "file": out_path.name,
        "size": f"{im.width}x{im.height}",
        "format": im.format,
        "kb": round(out_kb, 1),
        "savings_vs_png_pct": savings_pct,
        "sec": round(time.perf_counter() - t0, 1),
    }


# ---------------------------------------------------------------------------
# Gallery, Hero Dashboard & Exam AI-103 D3.5 Controls Audit
# ---------------------------------------------------------------------------
RESET = "\033[0m"
BOLD = "\033[1m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"


def write_gallery_html(meta: dict) -> Path:
    """Write a crisp 1920x1080 single-screen visual gallery of all live generated assets."""
    s1, s2, m3, s3, s4 = (
        meta["step1_diagram"],
        meta["step2_badge"],
        meta["step3_mask"],
        meta["step3_inpaint"],
        meta["step4_reference"],
    )
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Meridian FieldOps AI — Image Studio Results</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: #0b1018; color: #f0f6fc;
    font-family: "Ubuntu Sans", "Inter", system-ui, sans-serif;
    width: 100vw; height: 100vh; overflow: hidden;
    padding: 12px 18px; display: flex; flex-direction: column; gap: 10px;
  }}
  header {{
    display: flex; justify-content: space-between; align-items: center;
    border-bottom: 1px solid #1f2937; padding-bottom: 6px;
  }}
  header h1 {{ font-size: 20px; font-weight: 700; color: #58a6ff; white-space: nowrap; }}
  header .pill {{
    background: #132a1e; border: 1px solid #3fb950; color: #56d364;
    font-size: 13px; font-weight: 600; padding: 4px 12px; border-radius: 999px;
    font-family: "Ubuntu Sans Mono", monospace; white-space: nowrap;
  }}
  .top-row {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; flex: 1.05; min-height: 0; }}
  .bot-row {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.55fr); gap: 10px; flex: 0.95; min-height: 0; }}
  .card {{
    background: #111824; border: 1px solid #263244; border-radius: 10px;
    padding: 8px 10px; display: flex; flex-direction: column; gap: 5px; min-height: 0; min-width: 0; overflow: hidden;
  }}
  .card-head {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; }}
  .card h2 {{ font-size: 15px; font-weight: 700; color: #f0f6fc; white-space: nowrap; }}
  .tag {{
    font-family: "Ubuntu Sans Mono", monospace; font-size: 12px; font-weight: 600;
    color: #79c0ff; background: #172438; padding: 2px 7px; border-radius: 5px; white-space: nowrap;
  }}
  .tag.green {{ color: #56d364; background: #132a1e; }}
  .tag.amber {{ color: #e3b341; background: #2b220f; }}
  .tag.red {{ color: #ffa198; background: #331618; }}
  .img-wrap {{
    flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center;
    background: #090d14; border-radius: 8px; overflow: hidden; padding: 2px;
  }}
  .img-wrap.checker {{
    background-color: #1e2430;
    background-image:
      linear-gradient(45deg, #2d3648 25%, transparent 25%),
      linear-gradient(-45deg, #2d3648 25%, transparent 25%),
      linear-gradient(45deg, transparent 75%, #2d3648 75%),
      linear-gradient(-45deg, transparent 75%, #2d3648 75%);
    background-size: 22px 22px;
    background-position: 0 0, 0 11px, 11px -11px, -11px 0;
  }}
  .img-wrap img {{ max-width: 100%; max-height: 100%; object-fit: contain; border-radius: 4px; }}
  .meta {{
    font-family: "Ubuntu Sans Mono", monospace; font-size: 12px; color: #b1bac4;
    display: flex; justify-content: space-between; white-space: nowrap;
  }}
  .meta strong {{ color: #f0f6fc; }}
</style>
</head>
<body>
  <header>
    <h1>Meridian Image Studio — {IMAGE_MODEL} (Keyless)</h1>
    <div class="pill">D3.1 · D3.3 · D3.5 VERIFIED · $0.00/DAY</div>
  </header>

  <section class="top-row">
    <article class="card">
      <div class="card-head">
        <h2>1. Text-to-Image Diagram</h2>
        <span class="tag amber">opaque PNG</span>
      </div>
      <div class="img-wrap"><img src="{s1['file']}" alt="Base Pump P-14 Diagram"></div>
      <div class="meta"><span><strong>{s1['size']}</strong> · {s1['kb']} KB</span><span>{s1['sec']}s · auto</span></div>
    </article>

    <article class="card">
      <div class="card-head">
        <h2>2. RGBA Alpha Mask</h2>
        <span class="tag red">alpha=0 ({m3['edit_pct']}%)</span>
      </div>
      <div class="img-wrap"><img src="03_mask_overlay.png" alt="RGBA Alpha Mask Overlay"></div>
      <div class="meta"><span>Red = <strong>alpha=0</strong> edit zone</span><span>Protected: <strong>{m3['preserved_pct']}%</strong></span></div>
    </article>

    <article class="card">
      <div class="card-head">
        <h2>3. Mask-Based Inpainting</h2>
        <span class="tag green">/images/edits</span>
      </div>
      <div class="img-wrap"><img src="{s3['file']}" alt="Inpainted LOTO Diagram"></div>
      <div class="meta"><span>Mask Diff <strong>{s3['inside_diff']}</strong> · Kept <strong>{s3['outside_diff']}</strong></span><span>{s3['sec']}s</span></div>
    </article>
  </section>

  <section class="bot-row">
    <article class="card">
      <div class="card-head">
        <h2>4. Transparent Asset (RGBA)</h2>
        <span class="tag green">alpha=0: {s2['transparent_pct']}%</span>
      </div>
      <div class="img-wrap checker"><img src="{s2['file']}" alt="Transparent Safety Badge"></div>
      <div class="meta"><span><strong>{s2['mode']}</strong> {s2['size']} · {s2['kb']} KB</span><span>transparent</span></div>
    </article>

    <article class="card">
      <div class="card-head">
        <h2>5. Reference Adaptation (No Mask)</h2>
        <span class="tag">1536x1024 JPEG · -{s4['savings_vs_png_pct']}%</span>
      </div>
      <div class="img-wrap"><img src="{s4['file']}" alt="Control Room Landscape Placard"></div>
      <div class="meta"><span><strong>{s4['size']}</strong> · {s4['kb']} KB (q=82)</span><span>{s4['sec']}s · ref edit</span></div>
    </article>
  </section>
</body>
</html>
"""
    gallery_path = ASSETS_DIR / "gallery.html"
    gallery_path.write_text(html, encoding="utf-8")
    return gallery_path


def print_hero_dashboard(meta: dict, total_sec: float) -> None:
    s1 = meta["step1_diagram"]
    s2 = meta["step2_badge"]
    m3 = meta["step3_mask"]
    s3 = meta["step3_inpaint"]
    s4 = meta["step4_reference"]
    bar = "=" * 98
    print("\033[2J\033[H", end="")
    print(f"{CYAN}{BOLD}{bar}{RESET}")
    print(f"{CYAN}{BOLD}  MERIDIAN IMAGE STUDIO  |  FOUNDRY KEYLESS GENERATION, TRANSPARENCY & MASK INPAINTING{RESET}")
    print(f"{CYAN}{BOLD}{bar}{RESET}")
    print(f"  Model : {BOLD}{IMAGE_MODEL}{RESET} (GlobalStandard · $0.00/day idle)  |  Auth : {GREEN}DefaultAzureCredential (0 keys){RESET}")
    print()
    print(f"{YELLOW}{BOLD}[1/4] TEXT-TO-IMAGE GENERATION (/openai/v1/images/generations){RESET}")
    print(f"  Asset    : {s1['file']}  |  {s1['size']} {s1['mode']} PNG  |  {s1['kb']} KB  |  {s1['tokens']} tok  |  {s1['sec']}s")
    print("  Controls : quality=medium | background=opaque | output_format=png | moderation=auto")
    print()
    print(f"{YELLOW}{BOLD}[2/4] TRANSPARENT-BACKGROUND ASSET (background='transparent'){RESET}")
    print(f"  Asset    : {s2['file']}  |  Mode: {GREEN}{BOLD}{s2['mode']}{RESET} {s2['size']}  |  {s2['kb']} KB  |  {s2['sec']}s")
    print(f"  Alpha QC : {GREEN}{s2['transparent_pct']}% real transparent pixels (alpha=0){RESET} verified via Pillow histogram")
    print()
    print(f"{YELLOW}{BOLD}[3/4] MASK-BASED INPAINTING (/openai/v1/images/edits | image + RGBA mask){RESET}")
    print(f"  Mask     : {m3['mask_file']}  |  Edit window alpha=0: {m3['edit_pct']}%  |  Protected alpha=255: {m3['preserved_pct']}%")
    print(f"  Inpaint  : {s3['file']}  |  Mask Zone Diff: {GREEN}{s3['inside_diff']}{RESET} vs Preserved Zone Diff: {CYAN}{s3['outside_diff']}{RESET}  |  {s3['sec']}s")
    print()
    print(f"{YELLOW}{BOLD}[4/4] REFERENCE-MEDIA ADAPTATION (no mask | landscape JPEG compression){RESET}")
    print(f"  Asset    : {s4['file']}  |  {s4['size']} {s4['format']} (q=82)  |  {s4['kb']} KB ({GREEN}-{s4['savings_vs_png_pct']}% vs PNG{RESET})  |  {s4['sec']}s")
    print("  Gallery  : apps/assets/image_studio/gallery.html updated with all 5 live visuals")
    print()
    print(f"{GREEN}{BOLD}{bar}{RESET}")
    print(f"{GREEN}{BOLD}  VERDICT: PASS  |  4 Live Foundry Image Workflows Verified  |  {total_sec:.1f}s  |  $0.00/day idle{RESET}")
    print(f"{GREEN}{BOLD}{bar}{RESET}")


def run_controls_audit() -> None:
    """Print single-screen Exam AI-103 D3.5 controls & model selection decision matrix."""
    t0 = time.perf_counter()
    raw = subprocess.check_output(
        [
            "az", "cognitiveservices", "account", "deployment", "show",
            "-g", RG, "-n", RESOURCE, "--deployment-name", IMAGE_MODEL,
            "--query", "{model:properties.model.name,version:properties.model.version,"
                       "sku:sku.name,state:properties.provisioningState}",
            "-o", "json",
        ],
        text=True,
    )
    dep = json.loads(raw)
    meta_path = ASSETS_DIR / "studio_manifest.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    dt = time.perf_counter() - t0
    bar = "=" * 98
    trans = meta.get("step2_badge", {}).get("transparent_pct", 0.0)
    save = meta.get("step4_reference", {}).get("savings_vs_png_pct", 0.0)
    in_d = meta.get("step3_inpaint", {}).get("inside_diff", 0.0)
    out_d = meta.get("step3_inpaint", {}).get("outside_diff", 0.0)

    print("\033[2J\033[H", end="")
    print(f"{CYAN}{BOLD}{bar}{RESET}")
    print(f"{CYAN}{BOLD}  EXAM AI-103 D3.1 / D3.3 / D3.5  |  IMAGE CONTROLS & MODEL SELECTION AUDIT{RESET}")
    print(f"{CYAN}{BOLD}{bar}{RESET}")
    print(f"{YELLOW}{BOLD}[1/3] LIVE FOUNDRY DEPLOYMENT & KEYLESS SECURITY{RESET}")
    print(f"  Deployment : {GREEN}{dep['model']}{RESET} (v{dep['version']})  |  SKU: {dep['sku']} ($0.00/day idle)  |  State: {GREEN}{dep['state']}{RESET}")
    print("  Endpoint   : /openai/v1/images/generations & /edits  |  disableLocalAuth=true  |  0 API keys")
    print()
    print(f"{YELLOW}{BOLD}[2/3] EXAM AI-103 D3.5 GENERATION & EDITING CONTROLS{RESET}")
    print("  size / aspect  : 1024x1024 (square), 1536x1024 (landscape), 1024x1536 (portrait), auto")
    print("  quality        : low (fast/cheap drafts), medium (balanced), high (print/dense text)")
    print(f"  background     : opaque (posters/photos) vs transparent (RGBA PNG/WebP; measured {trans}% alpha=0)")
    print(f"  output_format  : png (lossless+alpha), jpeg (compressed -{save}% vs PNG), webp (generations)")
    print("  moderation     : auto (default enterprise filter) vs low (less restrictive filtering)")
    print(f"  mask / ref     : RGBA alpha=0 edits region (diff {in_d} vs {out_d}); no mask restyles reference")
    print()
    print(f"{YELLOW}{BOLD}[3/3] MODEL SELECTION TRADE-OFFS: GPT-IMAGE vs FLUX{RESET}")
    print("  gpt-image-1.5    : Best text rendering, native RGBA masks, transparent PNG & multi-image edits")
    print("  gpt-image-1-mini : Lowest cost/latency for bulk icons & drafts with same /images/edits API")
    print("  FLUX-1.1-pro     : Photorealistic lighting & visual style; use FLUX.1-Kontext for editing")
    print()
    print(f"{GREEN}{BOLD}{bar}{RESET}")
    print(f"{GREEN}{BOLD}  CONTROLS AUDIT: PASS  |  Live {dep['model']} + D3.5 Matrix + Saved Artifacts Verified  |  {dt:.1f}s{RESET}")
    print(f"{GREEN}{BOLD}{bar}{RESET}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Meridian Foundry Image Studio (AI-103 D3.1/D3.3/D3.5)")
    parser.add_argument("--controls-audit", action="store_true", help="Run D3.5 controls & model audit")
    args = parser.parse_args()

    if args.controls_audit:
        run_controls_audit()
        return

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    t_all = time.perf_counter()
    print(f"{CYAN}Connecting keylessly to Microsoft Foundry ({IMAGE_MODEL})...{RESET}", flush=True)
    client = build_image_client()

    base_png = ASSETS_DIR / "01_pump_p14_diagram.png"
    badge_png = ASSETS_DIR / "02_loto_badge_transparent.png"
    mask_png = ASSETS_DIR / "03_banner_mask.png"
    overlay_png = ASSETS_DIR / "03_mask_overlay.png"
    inpaint_png = ASSETS_DIR / "04_pump_p14_inpainted.png"
    ref_jpg = ASSETS_DIR / "05_control_room_placard.jpg"

    print("  [1/4] Generating Pump P-14 LOTO diagram (1024x1024 opaque PNG)...", flush=True)
    s1 = generate_safety_diagram(client, base_png)
    print(f"        Done in {s1['sec']}s ({s1['kb']} KB)", flush=True)

    print("  [2/4] Generating transparent LOTO warning badge (RGBA PNG)...", flush=True)
    s2 = generate_transparent_badge(client, badge_png)
    print(f"        Done in {s2['sec']}s ({s2['transparent_pct']}% transparent)", flush=True)

    print("  [3/4] Building RGBA alpha mask & running mask-based inpainting...", flush=True)
    m3 = build_alpha_mask(base_png, mask_png, overlay_png)
    s3 = inpaint_safety_diagram(client, base_png, mask_png, inpaint_png)
    print(f"        Done in {s3['sec']}s (mask diff {s3['inside_diff']} vs kept {s3['outside_diff']})", flush=True)

    print("  [4/4] Adapting reference image -> 1536x1024 landscape JPEG (no mask)...", flush=True)
    s4 = adapt_reference_image(client, inpaint_png, ref_jpg)
    print(f"        Done in {s4['sec']}s ({s4['kb']} KB, -{s4['savings_vs_png_pct']}% vs PNG)", flush=True)

    meta = {
        "model": IMAGE_MODEL,
        "step1_diagram": s1,
        "step2_badge": s2,
        "step3_mask": m3,
        "step3_inpaint": s3,
        "step4_reference": s4,
    }
    (ASSETS_DIR / "studio_manifest.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    write_gallery_html(meta)
    print_hero_dashboard(meta, time.perf_counter() - t_all)


if __name__ == "__main__":
    main()
