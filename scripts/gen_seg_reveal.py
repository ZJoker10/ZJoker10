#!/usr/bin/env python3
"""Generate assets/seg-reveal.svg from real WHU segmentation output panels.

Source: scripts/data/whu_tile.jpg (input RGB) and scripts/data/whu_overlay.jpg
(predicted overlay), both cropped from the real phase-1 figure
phase1 docs/building_example.png in the remote-sensing-segmentation project.
The building mask overlay sweeps left to right behind a scanning line while a
counter settles on 0.884 test IoU · WHU. Fixed seed, deterministic output.
"""

from __future__ import annotations

import base64
from pathlib import Path

from theme import (
    AMBER,
    BG_DEEP,
    BORDER,
    CYAN,
    FAINT,
    GRID,
    MONO,
    MUTED,
    REDUCED_MOTION_CSS,
    TEXT,
    panel_background,
    shared_defs,
    svg_open,
)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "scripts" / "data"
OUT = ROOT / "assets" / "seg-reveal.svg"

SEED = 20261222
WIDTH, HEIGHT = 860, 280
DURATION_S = 8.0
TILE_X, TILE_Y, TILE_SIZE = 44, 46, 200
SWEEP_END = 0.68
HOLD_END = 0.88


def _data_uri(path: Path, mime: str) -> str:
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _counter_values(count: int = 16) -> list[str]:
    # Ease-out ramp to the real reported rounded metric (0.884 test IoU, WHU).
    values = []
    for index in range(count):
        fraction = index / (count - 1)
        value = 0.884 * (1.0 - (1.0 - fraction) ** 2)
        values.append(f"{value:.3f}")
    values[-1] = "0.884"
    return values


def build_svg() -> str:
    tile_uri = _data_uri(DATA / "whu_tile.jpg", "image/jpeg")
    overlay_uri = _data_uri(DATA / "whu_overlay.jpg", "image/jpeg")
    counter_values = _counter_values()
    counter_count = len(counter_values)
    reel_height = 58
    reel_key_times = [
        (index / (counter_count - 1)) * SWEEP_END for index in range(counter_count)
    ]
    key_times_counter = ";".join(
        "0" if i == 0 else f"{value:.5f}" for i, value in enumerate(reel_key_times)
    )
    translate_values = ";".join(
        f"0 {0 if index == 0 else -index * reel_height}" for index in range(counter_count)
    )

    parts: list[str] = [
        svg_open(
            WIDTH,
            HEIGHT,
            "Remote sensing segmentation reveal: real WHU aerial tile with predicted building mask sweeping left to right, counter settling at 0.884 test IoU WHU",
        ),
        "<style>",
        REDUCED_MOTION_CSS,
        ".reduced-static { display: none; }",
        "</style>",
        *shared_defs(WIDTH, HEIGHT),
        "<defs>",
        f'  <clipPath id="tileClip"><rect x="{TILE_X}" y="{TILE_Y}" width="{TILE_SIZE}" height="{TILE_SIZE}" rx="8"/></clipPath>',
        '  <clipPath id="revealClip">',
        f'    <rect x="{TILE_X}" y="{TILE_Y}" width="0" height="{TILE_SIZE}">',
        f'      <animate attributeName="width" values="0;{TILE_SIZE};{TILE_SIZE};0" '
        f'keyTimes="0;{SWEEP_END};{HOLD_END};1" dur="{DURATION_S:.1f}s" '
        'repeatCount="indefinite"/>',
        "    </rect>",
        "  </clipPath>",
        f'  <clipPath id="counterClip"><rect x="300" y="80" width="170" height="{reel_height}"/></clipPath>',
        "</defs>",
        *panel_background(WIDTH, HEIGHT),
        f'<rect x="{TILE_X}" y="{TILE_Y}" width="{TILE_SIZE}" height="{TILE_SIZE}" rx="8" fill="{BG_DEEP}"/>',
        f'<image href="{tile_uri}" x="{TILE_X}" y="{TILE_Y}" width="{TILE_SIZE}" height="{TILE_SIZE}" '
        'preserveAspectRatio="xMidYMid slice" clip-path="url(#tileClip)"/>',
        # Animated overlay reveal.
        '<g class="motion-only" clip-path="url(#tileClip)">',
        f'  <image href="{overlay_uri}" x="{TILE_X}" y="{TILE_Y}" width="{TILE_SIZE}" '
        f'height="{TILE_SIZE}" preserveAspectRatio="xMidYMid slice" clip-path="url(#revealClip)"/>',
        "</g>",
        # Static full overlay for reduced motion.
        '<g class="reduced-static" clip-path="url(#tileClip)">',
        f'  <image href="{overlay_uri}" x="{TILE_X}" y="{TILE_Y}" width="{TILE_SIZE}" '
        f'height="{TILE_SIZE}" preserveAspectRatio="xMidYMid slice"/>',
        "</g>",
        # Animated scanning line (translated group; avoids zero-width filter bbox).
        '<g class="motion-only">',
        f'  <animateTransform attributeName="transform" type="translate" '
        f'values="{TILE_X} 0;{TILE_X + TILE_SIZE} 0;{TILE_X + TILE_SIZE} 0;{TILE_X} 0" '
        f'keyTimes="0;{SWEEP_END};{HOLD_END};1" dur="{DURATION_S:.1f}s" '
        'repeatCount="indefinite"/>',
        f'  <animate attributeName="opacity" values="1;1;0;0" '
        f'keyTimes="0;{SWEEP_END};{SWEEP_END + 0.01:.2f};1" dur="{DURATION_S:.1f}s" '
        'repeatCount="indefinite"/>',
        f'  <line x1="0" y1="{TILE_Y}" x2="0" y2="{TILE_Y + TILE_SIZE}" stroke="{AMBER}" '
        'stroke-width="6" opacity="0.22"/>',
        f'  <line x1="0" y1="{TILE_Y}" x2="0" y2="{TILE_Y + TILE_SIZE}" stroke="{AMBER}" '
        'stroke-width="1.6"/>',
        f'  <line x1="-5" y1="{TILE_Y}" x2="5" y2="{TILE_Y}" stroke="{AMBER}" stroke-width="1.5"/>',
        f'  <line x1="-5" y1="{TILE_Y + TILE_SIZE}" x2="5" y2="{TILE_Y + TILE_SIZE}" '
        f'stroke="{AMBER}" stroke-width="1.5"/>',
        "</g>",
        # Tile frame and corner brackets.
        f'<rect x="{TILE_X}" y="{TILE_Y}" width="{TILE_SIZE}" height="{TILE_SIZE}" rx="8" '
        f'fill="none" stroke="{BORDER}" stroke-width="1"/>',
        f'<path d="M {TILE_X - 4} {TILE_Y + 18} V {TILE_Y - 4} H {TILE_X + 18}" fill="none" stroke="{CYAN}" stroke-width="1.2"/>',
        f'<path d="M {TILE_X + TILE_SIZE - 18} {TILE_Y - 4} H {TILE_X + TILE_SIZE + 4} V {TILE_Y + 18}" fill="none" stroke="{CYAN}" stroke-width="1.2"/>',
        f'<path d="M {TILE_X - 4} {TILE_Y + TILE_SIZE - 18} V {TILE_Y + TILE_SIZE + 4} H {TILE_X + 18}" fill="none" stroke="{CYAN}" stroke-width="1.2"/>',
        f'<path d="M {TILE_X + TILE_SIZE - 18} {TILE_Y + TILE_SIZE + 4} H {TILE_X + TILE_SIZE + 4} V {TILE_Y + TILE_SIZE - 18}" fill="none" stroke="{CYAN}" stroke-width="1.2"/>',
        # Header.
        f'<text x="32" y="32" font-family="{MONO}" font-size="9.5" fill="{CYAN}" letter-spacing="1.5">REMOTE SENSING · BUILDING EXTRACTION</text>',
        f'<text x="828" y="32" text-anchor="end" font-family="{MONO}" font-size="9.5" fill="{MUTED}">WHU · 0.30 m/px · PHASE 1 PREDICTION</text>',
        f'<line x1="276" y1="46" x2="276" y2="246" stroke="{GRID}" stroke-width="1"/>',
        # Right readout.
        f'<text x="300" y="62" font-family="{MONO}" font-size="9" fill="{CYAN}" letter-spacing="1.4">MASK SWEEP · TEST TILE</text>',
        # Animated counter reel.
        '<g class="motion-only" clip-path="url(#counterClip)">',
        f'  <g>',
        f'    <animateTransform attributeName="transform" type="translate" '
        f'values="{translate_values}" keyTimes="{key_times_counter}" calcMode="discrete" '
        f'dur="{DURATION_S:.1f}s" repeatCount="indefinite"/>',
    ]
    for index, value in enumerate(counter_values):
        parts.append(
            f'    <text x="300" y="{124 + index * reel_height}" font-family="{MONO}" '
            f'font-size="46" font-weight="700" fill="{CYAN}">{value}</text>'
        )
    parts.extend(
        [
            "  </g>",
            "</g>",
            # Reduced-motion static final counter.
            f'<text class="reduced-static" x="300" y="124" font-family="{MONO}" '
            f'font-size="46" font-weight="700" fill="{CYAN}">0.884</text>',
            f'<text x="486" y="122" font-family="{MONO}" font-size="15" fill="{TEXT}">test IoU · WHU</text>',
            f'<text x="300" y="158" font-family="{MONO}" font-size="10.5" fill="{MUTED}">0.8841 IoU · 0.9385 F1 (WHU test)</text>',
            f'<text x="300" y="174" font-family="{MONO}" font-size="10.5" fill="{MUTED}">0.7064 water IoU (LoveDA)</text>',
            f'<line x1="300" y1="190" x2="828" y2="190" stroke="{GRID}" stroke-width="1"/>',
            f'<text x="300" y="210" font-family="{MONO}" font-size="8.5" fill="{CYAN}" letter-spacing="1.2">MODEL</text>',
            f'<text x="300" y="226" font-family="{MONO}" font-size="11" fill="{TEXT}">ResNet34 U-Net · phase 1 · tiled 512 px inference</text>',
            f'<text x="300" y="246" font-family="{MONO}" font-size="8.5" fill="{CYAN}" letter-spacing="1.2">LABELS</text>',
            f'<text x="300" y="262" font-family="{MONO}" font-size="11" fill="{TEXT}">building (WHU) · water (LoveDA)</text>',
            f'<text x="{TILE_X}" y="266" font-family="{MONO}" font-size="8.5" fill="{FAINT}">input RGB → predicted overlay</text>',
            f'<text x="828" y="266" text-anchor="end" font-family="{MONO}" font-size="8.5" fill="{FAINT}">real output · docs/building_example.png</text>',
            "</svg>",
        ]
    )
    return "\n".join(parts) + "\n"


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build_svg(), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
