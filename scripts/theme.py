"""Shared palette, typography, and small SVG helpers for generated assets.

The palette is defined once here and imported by every generator so the
profile visuals share one instrument-panel language.
"""

from __future__ import annotations

# Panel / background tones (#0b0f14 -> #111827 range)
BG_DEEP = "#0b0f14"
BG_PANEL = "#111827"
BG_INSET = "#0d141d"
BORDER = "#243244"
GRID = "#182331"
DIM = "#334155"

# Accents: cyan primary, amber secondary (used sparingly)
CYAN = "#00f7ff"
CYAN_DIM = "#0891a0"
AMBER = "#ffb454"
GREEN = "#3fb950"
RED = "#ff5d5d"

# Typography / text
TEXT = "#e6edf3"
MUTED = "#8b9bb0"
FAINT = "#5b6b7f"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

# Compatibility aliases used by the existing GitHub data cards.
PALETTE = [CYAN, AMBER, GREEN, "#7dd3fc", "#f472b6", "#a78bfa"]
LANG_COLORS = {
    "Python": CYAN,
    "Jupyter Notebook": AMBER,
    "C++": "#7dd3fc",
    "Java": AMBER,
    "JavaScript": "#facc15",
    "TypeScript": "#7dd3fc",
    "HTML": "#f472b6",
    "Shell": GREEN,
    "CMake": MUTED,
    "CSS": "#7dd3fc",
    "C": "#cbd5e1",
    "Makefile": AMBER,
}

REDUCED_MOTION_CSS = """@media (prefers-reduced-motion: reduce) {
  .motion-only, .smil-only { display: none !important; }
  .reduced-static { display: inline !important; }
  .css-anim { animation: none !important; }
}"""


def mix(color_a: str, color_b: str, t: float) -> str:
    """Linearly mix two #rrggbb colors. ``t`` is clamped to [0, 1]."""
    t = max(0.0, min(1.0, t))
    a = [int(color_a[i : i + 2], 16) for i in (1, 3, 5)]
    b = [int(color_b[i : i + 2], 16) for i in (1, 3, 5)]
    mixed = [round(x + (y - x) * t) for x, y in zip(a, b)]
    return "#" + "".join(f"{value:02x}" for value in mixed)


def svg_open(width: int, height: int, label: str, extra: str = "") -> str:
    """Return a well-formed SVG root opened for an asset."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{label}"{extra}>'
    )


def panel_background(width: int, height: int, radius: int = 14) -> list[str]:
    """Return standard panel, inset border, and thin grid lines."""
    return [
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="{radius}" '
        f'fill="{BG_DEEP}" stroke="{BORDER}" stroke-width="1"/>',
        f'<rect x="8" y="8" width="{width - 16}" height="{height - 16}" rx="{max(radius - 6, 2)}" '
        f'fill="url(#panelGlow)" stroke="{GRID}" stroke-width="1"/>',
    ]


def shared_defs(width: int, height: int) -> list[str]:
    """Shared defs: subtle background glow, grid pattern, soft SVG glow."""
    return [
        "<defs>",
        '  <radialGradient id="panelGlow" cx="0.2" cy="0.1" r="0.9">',
        f'    <stop offset="0" stop-color="{BG_PANEL}"/>',
        f'    <stop offset="0.7" stop-color="{BG_DEEP}"/>',
        f'    <stop offset="1" stop-color="{BG_DEEP}"/>',
        "  </radialGradient>",
        '  <linearGradient id="cyanAmber" x1="0" y1="0" x2="1" y2="0">',
        f'    <stop offset="0" stop-color="{CYAN}"/>',
        f'    <stop offset="1" stop-color="{AMBER}"/>',
        "  </linearGradient>",
        '  <pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse">',
        f'    <path d="M20 0H0V20" fill="none" stroke="{GRID}" stroke-width="1" opacity="0.65"/>',
        "  </pattern>",
        '  <filter id="glow" x="-40%" y="-40%" width="180%" height="180%">',
        f'    <feGaussianBlur stdDeviation="2.4" result="blur"/>',
        "    <feMerge>",
        "      <feMergeNode in=\"blur\"/>",
        "      <feMergeNode in=\"SourceGraphic\"/>",
        "    </feMerge>",
        "  </filter>",
        "</defs>",
    ]
