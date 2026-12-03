"""Generate a high-contrast industrial pressure gauge PNG for multimodal vision input.

Creates apps/assets/pump_p14_gauge.png showing Pump P-14 discharge pressure at
138 PSI inside the red over-pressure danger zone (>120 PSI max rated).
"""

from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size=size)


def _psi_to_deg(psi: float, max_psi: float = 160.0) -> float:
    """Map 0..160 PSI onto a 240-degree dial sweep (150 deg -> 390 deg)."""
    return 150.0 + (psi / max_psi) * 240.0


def generate_pump_gauge(
    output_path: Path,
    reading_psi: float = 138.0,
    max_safe_psi: float = 120.0,
) -> Path:
    """Render a crisp 1280x800 pressure gauge image and save it to disk."""
    width, height = 1280, 800
    img = Image.new("RGB", (width, height), "#0d1117")
    draw = ImageDraw.Draw(img)

    # Outer industrial instrument panel frame
    draw.rounded_rectangle(
        [36, 28, width - 36, height - 28],
        radius=28,
        fill="#161b22",
        outline="#30363d",
        width=4,
    )

    # Top title banner
    draw.text(
        (78, 56),
        "MERIDIAN FIELDOPS  |  PUMP P-14 DISCHARGE GAUGE",
        fill="#f0f6fc",
        font=_font(FONT_BOLD, 34),
    )
    draw.text(
        (78, 104),
        "EAST MANIFOLD STATION  •  MAX SAFE OPERATING LIMIT: 120 PSI",
        fill="#8b949e",
        font=_font(FONT_MONO, 22),
    )

    # Dial geometry (centered left-of-center so telemetry placard sits beside it)
    cx, cy = 430, 455
    outer_r = 285
    inner_r = 258

    # Metallic bezel & dark dial face
    draw.ellipse(
        [cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r],
        fill="#21262d",
        outline="#6e7681",
        width=8,
    )
    draw.ellipse(
        [cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r],
        fill="#0b0f14",
        outline="#30363d",
        width=3,
    )

    # Colored safety zone arcs (Green 0-100, Amber 100-120, Red 120-160)
    arc_r = 222
    arc_box = [cx - arc_r, cy - arc_r, cx + arc_r, cy + arc_r]
    zones = [
        (0, 100, "#2ea043"),
        (100, 120, "#d29922"),
        (120, 160, "#f85149"),
    ]
    for lo, hi, color in zones:
        draw.arc(
            arc_box,
            start=_psi_to_deg(lo),
            end=_psi_to_deg(hi),
            fill=color,
            width=26,
        )

    # Major & minor tick marks + numeric scale labels
    tick_font = _font(FONT_BOLD, 24)
    for psi in range(0, 161, 10):
        rad = math.radians(_psi_to_deg(psi))
        is_major = psi % 20 == 0
        r_out = 204
        r_in = 176 if is_major else 190
        x0, y0 = cx + r_in * math.cos(rad), cy + r_in * math.sin(rad)
        x1, y1 = cx + r_out * math.cos(rad), cy + r_out * math.sin(rad)
        tick_color = "#f85149" if psi >= int(max_safe_psi) else "#e6edf3"
        draw.line([(x0, y0), (x1, y1)], fill=tick_color, width=5 if is_major else 3)

        if is_major:
            r_lbl = 148
            lx = cx + r_lbl * math.cos(rad)
            ly = cy + r_lbl * math.sin(rad)
            label = str(psi)
            bbox = draw.textbbox((0, 0), label, font=tick_font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            draw.text((lx - tw / 2, ly - th / 2), label, fill=tick_color, font=tick_font)

    # Dial center label
    draw.text((cx - 32, cy - 82), "PSI", fill="#8b949e", font=_font(FONT_BOLD, 30))

    # Needle pointing to reading_psi (138 PSI)
    needle_rad = math.radians(_psi_to_deg(reading_psi))
    tip_x = cx + 195 * math.cos(needle_rad)
    tip_y = cy + 195 * math.sin(needle_rad)
    tail_x = cx - 44 * math.cos(needle_rad)
    tail_y = cy - 44 * math.sin(needle_rad)
    perp_x = -math.sin(needle_rad) * 11
    perp_y = math.cos(needle_rad) * 11
    needle_poly = [
        (tip_x, tip_y),
        (cx + perp_x, cy + perp_y),
        (tail_x, tail_y),
        (cx - perp_x, cy - perp_y),
    ]
    draw.polygon(needle_poly, fill="#ff4d4f")
    draw.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill="#e6edf3", outline="#30363d", width=4)

    # Embedded digital LCD readout at bottom of dial
    draw.rounded_rectangle(
        [cx - 102, cy + 105, cx + 102, cy + 178],
        radius=12,
        fill="#1c1113",
        outline="#f85149",
        width=3,
    )
    readout = f"{int(reading_psi)} PSI"
    rb = draw.textbbox((0, 0), readout, font=_font(FONT_MONO, 42))
    rw = rb[2] - rb[0]
    draw.text(
        (cx - rw / 2, cy + 118),
        readout,
        fill="#ff7b72",
        font=_font(FONT_MONO, 42),
    )

    # Right-side industrial status placard
    px0, py0, px1, py1 = 752, 195, 1222, 715
    draw.rounded_rectangle(
        [px0, py0, px1, py1],
        radius=18,
        fill="#0d1117",
        outline="#30363d",
        width=3,
    )

    # Red alarm badge (centered cleanly via textbbox)
    bx0, by0, bx1, by1 = px0 + 26, py0 + 28, px1 - 26, py0 + 98
    draw.rounded_rectangle(
        [bx0, by0, bx1, by1],
        radius=12,
        fill="#3d1418",
        outline="#f85149",
        width=3,
    )
    alarm_font = _font(FONT_BOLD, 24)
    alarm_txt = "ALARM: OVER-PRESSURE"
    ab = draw.textbbox((0, 0), alarm_txt, font=alarm_font)
    aw, ah = ab[2] - ab[0], ab[3] - ab[1]
    draw.text(
        ((bx0 + bx1 - aw) / 2, (by0 + by1 - ah) / 2 - 2),
        alarm_txt,
        fill="#ff7b72",
        font=alarm_font,
    )

    rows = [
        ("ASSET ID", "PUMP-P14", "#f0f6fc"),
        ("MEASURED", f"{int(reading_psi)} PSI", "#ff7b72"),
        ("MAX SAFE", f"{int(max_safe_psi)} PSI", "#3fb950"),
        ("EXCEEDANCE", f"+{int(reading_psi - max_safe_psi)} PSI", "#ff7b72"),
        ("ZONE", "RED DANGER", "#f85149"),
    ]
    y_cur = py0 + 132
    for key, val, color in rows:
        draw.text((px0 + 32, y_cur), key, fill="#8b949e", font=_font(FONT_MONO, 22))
        draw.text((px0 + 210, y_cur - 2), val, fill=color, font=_font(FONT_BOLD, 26))
        draw.line([(px0 + 28, y_cur + 46), (px1 - 28, y_cur + 46)], fill="#21262d", width=2)
        y_cur += 72

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format="PNG")
    return output_path


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "assets" / "pump_p14_gauge.png"
    saved = generate_pump_gauge(out)
    print(f"Generated synthetic gauge image: {saved} ({saved.stat().st_size:,} bytes)")
