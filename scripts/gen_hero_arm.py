#!/usr/bin/env python3
"""Generate assets/hero-arm.svg: an animated analytic elbow-up 2-link arm.

The end-effector target traces the letters "ZK" (with a Lissajous fallback if
the glyph route cannot be solved inside the arm's reach and joint limits).
160 keyframes are sampled over a seamless 8 s loop; SMIL rotate animations use
keyTimes/keySplines, and the end-effector trail is a dashed stroke whose offset
animates around the loop. Everything is deterministic (fixed seed).
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from theme import (
    AMBER,
    BG_DEEP,
    BG_INSET,
    BORDER,
    CYAN,
    CYAN_DIM,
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
OUT = ROOT / "assets" / "hero-arm.svg"

SEED = 20261222
WIDTH, HEIGHT = 860, 240
KEYFRAMES = 160
DURATION_S = 8.0

# Kinematic geometry in SVG coordinates (x right, y down).
BASE_X, BASE_Y = 200.0, 192.0
L1, L2 = 102.0, 88.0
REACH = L1 + L2
MIN_REACH = abs(L1 - L2)
SHOULDER_MIN, SHOULDER_MAX = -170.0, -10.0
ELBOW_MIN, ELBOW_MAX = 10.0, 170.0

# Closed target route: traces Z, then K, then returns along the bottom.
ZK_WAYPOINTS = [
    (238.0, 84.0), (292.0, 84.0), (238.0, 154.0), (292.0, 154.0),  # Z
    (320.0, 84.0), (320.0, 154.0),  # transit + K stem
    (320.0, 116.0), (352.0, 84.0), (320.0, 116.0), (352.0, 154.0),  # K arms
    (352.0, 174.0), (238.0, 174.0),  # return loop
]


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def solve_ik(px: float, py: float) -> dict:
    """Analytic elbow-up two-link IK with reach clamping and joint limits."""
    dx, dy = px - BASE_X, py - BASE_Y
    # Work in y-up math coordinates for the closed-form solution.
    tx, ty = dx, -dy
    distance = math.hypot(tx, ty)
    clamped_reach = False
    if distance > REACH - 1e-6:
        scale = (REACH - 1e-6) / distance
        tx, ty = tx * scale, ty * scale
        clamped_reach = True
    elif distance < MIN_REACH + 1e-6:
        scale = (MIN_REACH + 1e-6) / max(distance, 1e-9)
        tx, ty = tx * scale, ty * scale
        clamped_reach = True

    distance = math.hypot(tx, ty)
    cos_elbow = (distance * distance - L1 * L1 - L2 * L2) / (2.0 * L1 * L2)
    cos_elbow = _clamp(cos_elbow, -1.0, 1.0)
    # Elbow-up: choose the branch whose elbow is higher (smaller SVG y).
    candidates = []
    for sign in (-1.0, 1.0):
        elbow_math = sign * math.acos(cos_elbow)
        shoulder_math = math.atan2(ty, tx) - math.atan2(
            L2 * math.sin(elbow_math), L1 + L2 * math.cos(elbow_math)
        )
        elbow_svg_y = BASE_Y + L1 * math.sin(-shoulder_math)
        candidates.append((elbow_svg_y, shoulder_math, elbow_math))
    _, shoulder_math, elbow_math = min(candidates, key=lambda item: item[0])

    shoulder_svg = -math.degrees(shoulder_math)
    # Wrap shoulder angle to [-180, 180] before applying limits.
    shoulder_svg = (shoulder_svg + 180.0) % 360.0 - 180.0
    elbow_svg = -math.degrees(elbow_math)

    clamped_joint = False
    limited_shoulder = _clamp(shoulder_svg, SHOULDER_MIN, SHOULDER_MAX)
    limited_elbow = _clamp(elbow_svg, ELBOW_MIN, ELBOW_MAX)
    if abs(limited_shoulder - shoulder_svg) > 1e-6:
        clamped_joint = True
    if abs(limited_elbow - elbow_svg) > 1e-6:
        clamped_joint = True

    sh_rad = math.radians(limited_shoulder)
    el_rad = math.radians(limited_elbow)
    elbow_x = BASE_X + L1 * math.cos(sh_rad)
    elbow_y = BASE_Y + L1 * math.sin(sh_rad)
    # Elbow-up solutions in this workspace bend clockwise in SVG coordinates.
    abs_second = sh_rad + el_rad
    ee_x = elbow_x + L2 * math.cos(abs_second)
    ee_y = elbow_y + L2 * math.sin(abs_second)

    return {
        "shoulder": limited_shoulder,
        "elbow": limited_elbow,
        "elbow_pos": (elbow_x, elbow_y),
        "end_effector": (ee_x, ee_y),
        "target": (px, py),
        "clamped": clamped_reach or clamped_joint,
    }


def _resample_closed_polyline(points: list[tuple[float, float]], count: int) -> np.ndarray:
    pts = np.asarray(points, dtype=float)
    closed = np.vstack([pts, pts[0]])
    seg = np.diff(closed, axis=0)
    lengths = np.hypot(seg[:, 0], seg[:, 1])
    cumulative = np.concatenate([[0.0], np.cumsum(lengths)])
    total = float(cumulative[-1])
    samples = np.linspace(0.0, total, count)
    result = np.empty((count, 2), dtype=float)
    for i, s in enumerate(samples):
        index = int(np.searchsorted(cumulative, s, side="right") - 1)
        index = min(index, len(seg) - 1)
        span = lengths[index]
        frac = 0.0 if span == 0 else (s - cumulative[index]) / span
        result[i] = closed[index] + frac * seg[index]
    return result


def _lissajous_route(count: int) -> np.ndarray:
    t = np.linspace(0.0, 2.0 * math.pi, count)
    center_x, center_y = BASE_X + 82.0, BASE_Y - 88.0
    x = center_x + 64.0 * np.sin(3.0 * t + 0.35)
    y = center_y + 50.0 * np.sin(2.0 * t)
    return np.column_stack([x, y])


def _fmt(value: float, digits: int = 2) -> str:
    text = f"{value:.{digits}f}"
    if text.startswith("-0") and float(text) == 0.0:
        text = text[1:]
    return text


def _polyline_path(points: list[tuple[float, float]] | np.ndarray, close: bool = False) -> str:
    coords = [f"{_fmt(x)} {_fmt(y)}" for x, y in points]
    path = "M " + " L ".join(coords)
    return path + (" Z" if close else "")


def _arm_group(shoulder: float, elbow: float, classes: str = "") -> list[str]:
    class_attr = f' class="{classes}"' if classes else ""
    return [
        f'<g{class_attr} transform="translate({_fmt(BASE_X)},{_fmt(BASE_Y)})">',
        f'  <g transform="rotate({_fmt(shoulder)})">',
        f'    <line x1="0" y1="0" x2="{_fmt(L1)}" y2="0" stroke="{CYAN}" '
        'stroke-width="4.5" stroke-linecap="round"/>',
        f'    <line x1="0" y1="0" x2="{_fmt(L1)}" y2="0" stroke="{BG_INSET}" '
        'stroke-width="1.4" stroke-linecap="round" opacity="0.65"/>',
        f'    <g transform="translate({_fmt(L1)},0)">',
        f'      <g transform="rotate({_fmt(elbow)})">',
        f'        <line x1="0" y1="0" x2="{_fmt(L2)}" y2="0" stroke="{AMBER}" '
        'stroke-width="3.4" stroke-linecap="round"/>',
        f'        <line x1="0" y1="0" x2="{_fmt(L2)}" y2="0" stroke="{BG_INSET}" '
        'stroke-width="1.1" stroke-linecap="round" opacity="0.55"/>',
        f'        <circle cx="{_fmt(L2)}" cy="0" r="4.3" fill="{BG_DEEP}" '
        f'stroke="{AMBER}" stroke-width="1.6"/>',
        "      </g>",
        "    </g>",
        f'    <circle cx="{_fmt(L1)}" cy="0" r="3.6" fill="{BG_DEEP}" '
        f'stroke="{CYAN}" stroke-width="1.4"/>',
        "  </g>",
        f'  <circle cx="0" cy="0" r="6" fill="{BG_DEEP}" stroke="{CYAN}" stroke-width="1.4"/>',
        f'  <circle cx="0" cy="0" r="2.2" fill="{CYAN}"/>',
        "</g>",
    ]


def build_svg() -> str:
    rng = np.random.default_rng(SEED)
    del rng  # fixed seed reserved for deterministic decoration below

    targets = _resample_closed_polyline(ZK_WAYPOINTS, KEYFRAMES)
    solutions = [solve_ik(float(x), float(y)) for x, y in targets]
    clamped_fraction = sum(1 for sol in solutions if sol["clamped"]) / len(solutions)
    mode = "ZK"
    if clamped_fraction > 0.02:
        mode = "LISSAJOUS"
        targets = _lissajous_route(KEYFRAMES)
        solutions = [solve_ik(float(x), float(y)) for x, y in targets]

    shoulders = [sol["shoulder"] for sol in solutions]
    elbows = [sol["elbow"] for sol in solutions]
    ee_points = [sol["end_effector"] for sol in solutions]
    route_points = [(float(x), float(y)) for x, y in targets]

    key_times = ";".join(
        "0" if i == 0 else ("1" if i == KEYFRAMES - 1 else f"{i / (KEYFRAMES - 1):.6f}")
        for i in range(KEYFRAMES)
    )
    key_splines = ";".join(["0 0 1 1"] * (KEYFRAMES - 1))
    shoulder_values = ";".join(_fmt(value) for value in shoulders)
    elbow_values = ";".join(_fmt(value) for value in elbows)
    target_x_values = ";".join(_fmt(point[0]) for point in route_points)
    target_y_values = ";".join(_fmt(point[1]) for point in route_points)

    parts: list[str] = [
        svg_open(WIDTH, HEIGHT, "Animated planar two-link robot arm tracing the letters ZK with analytic elbow-up inverse kinematics"),
        "<style>",
        REDUCED_MOTION_CSS,
        ".reduced-static { display: none; }",
        "</style>",
        *shared_defs(WIDTH, HEIGHT),
        "<defs>",
        '  <clipPath id="plotClip">',
        '    <rect x="20" y="46" width="408" height="184" rx="8"/>',
        "  </clipPath>",
        "</defs>",
        *panel_background(WIDTH, HEIGHT),
        f'<rect x="20" y="46" width="408" height="184" rx="8" fill="url(#grid)" clip-path="url(#plotClip)" opacity="0.55"/>',
        f'<text x="30" y="32" font-family="{MONO}" font-size="9.5" fill="{CYAN}" letter-spacing="1.5">IK PLAYGROUND · 2R PLANAR ARM</text>',
        f'<text x="418" y="32" text-anchor="end" font-family="{MONO}" font-size="9.5" fill="{MUTED}">LOOP {DURATION_S:.1f}s · {KEYFRAMES} KEYFRAMES</text>',
        f'<line x1="444" y1="22" x2="444" y2="218" stroke="{GRID}" stroke-width="1"/>',
    ]

    # Plot: workspace circle, faint target route, and glyph guides.
    parts.append('<g clip-path="url(#plotClip)">')
    parts.append(
        f'<circle cx="{_fmt(BASE_X)}" cy="{_fmt(BASE_Y)}" r="{_fmt(REACH)}" fill="none" '
        f'stroke="{CYAN_DIM}" stroke-width="1" stroke-dasharray="3 6" opacity="0.55"/>'
    )
    parts.append(
        f'<circle cx="{_fmt(BASE_X)}" cy="{_fmt(BASE_Y)}" r="{_fmt(MIN_REACH)}" fill="none" '
        f'stroke="{GRID}" stroke-width="1" opacity="0.8"/>'
    )
    parts.append(
        f'<path d="{_polyline_path(route_points, close=True)}" fill="none" stroke="{CYAN}" '
        'stroke-width="1" opacity="0.16"/>'
    )
    # Draw Z and K glyph strokes independently of the return route.
    z_path = _polyline_path(ZK_WAYPOINTS[0:4])
    k_paths = [
        _polyline_path([ZK_WAYPOINTS[4], ZK_WAYPOINTS[5]]),
        _polyline_path([(320.0, 116.0), (352.0, 84.0)]),
        _polyline_path([(320.0, 116.0), (352.0, 154.0)]),
    ]
    parts.append(
        f'<path d="{z_path}" fill="none" stroke="{CYAN}" stroke-width="1.4" '
        'stroke-linecap="round" stroke-linejoin="round" opacity="0.36"/>'
    )
    for k_path in k_paths:
        parts.append(
            f'<path d="{k_path}" fill="none" stroke="{CYAN}" stroke-width="1.4" '
            'stroke-linecap="round" opacity="0.36"/>'
        )

    # Fading end-effector trail on a closed path; dashoffset advances one period.
    ee_path = _polyline_path(ee_points, close=True)
    parts.append(
        f'<path d="{ee_path}" fill="none" stroke="{CYAN}" stroke-width="1" '
        'opacity="0.14" stroke-linejoin="round"/>'
    )
    for dash, width, opacity, speed_offset in (
        ("150 850", 2.2, 0.75, 0.0),
        ("60 940", 2.8, 0.95, 0.0),
        ("20 980", 3.2, 1.0, 0.0),
    ):
        parts.append(
            f'<path class="motion-only" d="{ee_path}" fill="none" stroke="{CYAN}" '
            f'stroke-width="{width}" stroke-linecap="round" stroke-dasharray="{dash}" '
            f'opacity="{opacity}" pathLength="1000" filter="url(#glow)">'
            f'<animate attributeName="stroke-dashoffset" from="0" to="-1000" '
            f'dur="{DURATION_S:.1f}s" repeatCount="indefinite"/>'
            "</path>"
        )

    # Animated arm (hidden under prefers-reduced-motion).
    parts.append(f'<g class="motion-only">')
    parts.append(f'  <g transform="translate({_fmt(BASE_X)},{_fmt(BASE_Y)})">')
    parts.append('    <g id="shoulder">')
    parts.append(
        f'      <animateTransform attributeName="transform" type="rotate" '
        f'values="{shoulder_values}" keyTimes="{key_times}" keySplines="{key_splines}" '
        f'calcMode="spline" dur="{DURATION_S:.1f}s" repeatCount="indefinite"/>'
    )
    parts.append(
        f'      <line x1="0" y1="0" x2="{_fmt(L1)}" y2="0" stroke="{CYAN}" '
        'stroke-width="4.5" stroke-linecap="round"/>'
    )
    parts.append(
        f'      <line x1="0" y1="0" x2="{_fmt(L1)}" y2="0" stroke="{BG_INSET}" '
        'stroke-width="1.4" stroke-linecap="round" opacity="0.65"/>'
    )
    parts.append(f'      <g transform="translate({_fmt(L1)},0)">')
    parts.append('        <g id="elbow">')
    parts.append(
        f'          <animateTransform attributeName="transform" type="rotate" '
        f'values="{elbow_values}" keyTimes="{key_times}" keySplines="{key_splines}" '
        f'calcMode="spline" dur="{DURATION_S:.1f}s" repeatCount="indefinite"/>'
    )
    parts.append(
        f'          <line x1="0" y1="0" x2="{_fmt(L2)}" y2="0" stroke="{AMBER}" '
        'stroke-width="3.4" stroke-linecap="round"/>'
    )
    parts.append(
        f'          <line x1="0" y1="0" x2="{_fmt(L2)}" y2="0" stroke="{BG_INSET}" '
        'stroke-width="1.1" stroke-linecap="round" opacity="0.55"/>'
    )
    parts.append(
        f'          <circle cx="{_fmt(L2)}" cy="0" r="4.3" fill="{BG_DEEP}" '
        f'stroke="{AMBER}" stroke-width="1.6"/>'
    )
    parts.append('        </g>')
    parts.append('      </g>')
    parts.append(
        f'      <circle cx="{_fmt(L1)}" cy="0" r="3.6" fill="{BG_DEEP}" '
        f'stroke="{CYAN}" stroke-width="1.4"/>'
    )
    parts.append('    </g>')
    parts.append(f'    <circle cx="0" cy="0" r="6" fill="{BG_DEEP}" stroke="{CYAN}" stroke-width="1.4"/>')
    parts.append(f'    <circle cx="0" cy="0" r="2.2" fill="{CYAN}"/>')
    parts.append('  </g>')
    parts.append(
        f'  <circle r="4.6" fill="{AMBER}" filter="url(#glow)">'
        f'<animate attributeName="cx" values="{target_x_values}" keyTimes="{key_times}" '
        f'keySplines="{key_splines}" calcMode="spline" dur="{DURATION_S:.1f}s" '
        'repeatCount="indefinite"/>'
        f'<animate attributeName="cy" values="{target_y_values}" keyTimes="{key_times}" '
        f'keySplines="{key_splines}" calcMode="spline" dur="{DURATION_S:.1f}s" '
        'repeatCount="indefinite"/>'
        "</circle>"
    )
    parts.append('</g>')

    # Static fallback pose for reduced motion.
    pose_index = KEYFRAMES // 3
    pose = solutions[pose_index]
    parts.extend(_arm_group(pose["shoulder"], pose["elbow"], "reduced-static"))
    pose_target = pose["target"]
    parts.append(
        f'<circle class="reduced-static" cx="{_fmt(pose_target[0])}" cy="{_fmt(pose_target[1])}" '
        f'r="4.6" fill="{AMBER}" filter="url(#glow)"/>'
    )
    # Keep the EE trail visible as a static overlay under reduced motion.
    parts.append(
        f'<path class="reduced-static" d="{ee_path}" fill="none" stroke="{CYAN}" '
        'stroke-width="1.6" opacity="0.45" stroke-linejoin="round"/>'
    )
    parts.append('</g>')

    # Right-hand instrument readout.
    text_x = 466
    parts.extend(
        [
            f'<text x="{text_x}" y="38" font-family="{MONO}" font-size="9.5" fill="{CYAN}" letter-spacing="1.5">HERO · KINEMATICS</text>',
            f'<text x="{text_x}" y="64" font-family="{MONO}" font-size="19" font-weight="700" fill="{TEXT}">ELBOW-UP · ANALYTIC IK</text>',
            f'<text x="{text_x}" y="82" font-family="{MONO}" font-size="10" fill="{MUTED}">closed-form · reach clamp · joint limits · deterministic</text>',
            f'<line x1="{text_x}" y1="96" x2="832" y2="96" stroke="{GRID}" stroke-width="1"/>',
            f'<text x="{text_x}" y="118" font-family="{MONO}" font-size="8.5" fill="{CYAN}" letter-spacing="1.2">TARGET PATH</text>',
            f'<text x="{text_x}" y="133" font-family="{MONO}" font-size="11" fill="{TEXT}">'
            f'{"&quot;ZK&quot; route · Lissajous fallback armed" if mode == "ZK" else "Lissajous fallback route"}</text>',
            f'<text x="{text_x}" y="158" font-family="{MONO}" font-size="8.5" fill="{CYAN}" letter-spacing="1.2">LINKS</text>',
            f'<text x="{text_x}" y="173" font-family="{MONO}" font-size="11" fill="{TEXT}">L1 {L1:.0f} · L2 {L2:.0f} · workspace r={REACH:.0f} px</text>',
            f'<text x="{text_x}" y="198" font-family="{MONO}" font-size="8.5" fill="{CYAN}" letter-spacing="1.2">MOTION</text>',
            f'<text x="{text_x}" y="213" font-family="{MONO}" font-size="11" fill="{TEXT}">{KEYFRAMES} keyframes · {DURATION_S:.1f} s seamless · SMIL</text>',
            f'<text x="832" y="228" text-anchor="end" font-family="{MONO}" font-size="8.5" fill="{FAINT}">end-effector trail via stroke-dashoffset</text>',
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
