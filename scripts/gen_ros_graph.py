#!/usr/bin/env python3
"""Generate assets/ros-graph.svg: read-only ROS 2 Demo Doctor graph.

Message packets move between nodes and topics via SMIL <animateMotion>; the
14 acceptance checks turn green one by one and the counter settles on
"14/14 acceptance checks passed" (47 unit tests, matching the README).
Deterministic output with a fixed seed.
"""

from __future__ import annotations

from pathlib import Path

from theme import (
    AMBER,
    BG_DEEP,
    BG_INSET,
    BG_PANEL,
    BORDER,
    CYAN,
    CYAN_DIM,
    DIM,
    FAINT,
    GREEN,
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
OUT = ROOT / "assets" / "ros-graph.svg"

SEED = 20261222
WIDTH, HEIGHT = 860, 360
DURATION_S = 8.0

CHECKS = [
    "healthy fixture returns 0 + scrubbed receipt",
    "broken fixture returns 1 · no new samples",
    "missing node reported as missing_node",
    "missing action server reported distinctly",
    "wrong topic type reported distinctly",
    "missing topic reported distinctly",
    "bad YAML returns 2 · writes no receipt",
    "out-of-bounds timeout rejected (exit 2)",
    "brief startup lag inside grace passes",
    "repeated runs byte-identical receipts",
    "private canary scrubbed from receipt",
    "existing receipt refused unchanged",
    "JSON + JUnit parse · allowlisted",
    "MuJoCo arm example passes headless",
]


def _rect_node(
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    name: str,
    stroke: str,
    fill: str = BG_PANEL,
    rx: float = 8.0,
    name_size: float = 10.5,
) -> list[str]:
    cx = x + w / 2
    return [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="1.1"/>',
        f'<text x="{cx:.1f}" y="{y + 13}" text-anchor="middle" font-family="{MONO}" '
        f'font-size="7.5" fill="{MUTED}" letter-spacing="0.9">{label}</text>',
        f'<text x="{cx:.1f}" y="{y + 28}" text-anchor="middle" font-family="{MONO}" '
        f'font-size="{name_size}" fill="{TEXT}">{name}</text>',
    ]


def _check_styles() -> list[str]:
    lines = [
        ".sq, .mk { animation-duration: 8s; animation-iteration-count: infinite; animation-timing-function: linear; }",
    ]
    for index in range(len(CHECKS)):
        start = 4.0 + index * 6.0
        on = start + 2.5
        lines.append(
            f"@keyframes sq{index} {{ 0%, {start:.2f}% {{ fill: {DIM}; }} {on:.2f}%, 100% {{ fill: {GREEN}; }} }}"
        )
        lines.append(
            f"@keyframes mk{index} {{ 0%, {start:.2f}% {{ opacity: 0; }} {on:.2f}%, 100% {{ opacity: 1; }} }}"
        )
    return lines


def build_svg() -> str:
    parts: list[str] = [
        svg_open(
            WIDTH,
            HEIGHT,
            "ROS 2 Demo Doctor graph with animated message packets and 14 acceptance checks turning green to 14/14 passed",
        ),
        "<style>",
        REDUCED_MOTION_CSS,
        ".reduced-static { display: none; }",
        *_check_styles(),
        "</style>",
        *shared_defs(WIDTH, HEIGHT),
        "<defs>",
        '  <marker id="arrowCyan" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">',
        f'    <path d="M 0 0 L 10 5 L 0 10 z" fill="{CYAN_DIM}"/>',
        "  </marker>",
        '  <marker id="arrowAmber" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">',
        f'    <path d="M 0 0 L 10 5 L 0 10 z" fill="{AMBER}"/>',
        "  </marker>",
        '  <marker id="arrowGreen" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">',
        f'    <path d="M 0 0 L 10 5 L 0 10 z" fill="{GREEN}"/>',
        "  </marker>",
        '  <clipPath id="countClip"><rect x="590" y="203" width="62" height="23"/></clipPath>',
        "</defs>",
        *panel_background(WIDTH, HEIGHT),
        # Header.
        f'<text x="32" y="30" font-family="{MONO}" font-size="9.5" fill="{CYAN}" letter-spacing="1.5">ROS 2 DEMO DOCTOR · READ-ONLY GRAPH PREFLIGHT</text>',
        f'<text x="828" y="30" text-anchor="end" font-family="{MONO}" font-size="9.5" fill="{MUTED}">NO PUBLISH · NO SERVICE CALLS · BOUNDED</text>',
        # Graph inset panel.
        f'<rect x="24" y="44" width="812" height="148" rx="8" fill="{BG_INSET}" stroke="{GRID}" stroke-width="1"/>',
        f'<rect x="24" y="44" width="812" height="148" rx="8" fill="url(#grid)" opacity="0.25"/>',
        # Edges with arrowheads.
        f'<path d="M 190 82 H 226" fill="none" stroke="{CYAN_DIM}" stroke-width="1.2" marker-end="url(#arrowCyan)"/>',
        f'<path d="M 190 144 H 226" fill="none" stroke="{AMBER}" stroke-width="1.2" stroke-dasharray="3 3" marker-end="url(#arrowAmber)"/>',
        f'<path d="M 410 82 C 442 82 444 113 470 113" fill="none" stroke="{CYAN_DIM}" stroke-width="1.2" marker-end="url(#arrowCyan)"/>',
        f'<path d="M 410 144 C 442 144 444 115 470 115" fill="none" stroke="{AMBER}" stroke-width="1.1" stroke-dasharray="3 3" marker-end="url(#arrowAmber)"/>',
        f'<path d="M 636 114 H 668" fill="none" stroke="{GREEN}" stroke-width="1.2" marker-end="url(#arrowGreen)"/>',
        f'<text x="304" y="118" text-anchor="middle" font-family="{MONO}" font-size="7.5" fill="{FAINT}">subscribes</text>',
        f'<text x="444" y="154" text-anchor="middle" font-family="{MONO}" font-size="7.5" fill="{FAINT}">discover only</text>',
        # Nodes and topics.
        *_rect_node(44, 62, 146, 40, "NODE", "/mujoco_sim_node", CYAN_DIM),
        *_rect_node(44, 124, 146, 40, "NODE · ACTION SERVER", "/ik_node", AMBER),
        *_rect_node(232, 62, 178, 40, "TOPIC · sensor_msgs/JointState", "/joint_states_sim", CYAN_DIM, fill=BG_DEEP, rx=20, name_size=10),
        *_rect_node(232, 124, 178, 40, "ACTION · ik_arm/action/ComputeIK", "/compute_ik", AMBER, fill=BG_DEEP, rx=20, name_size=10),
        # Checker node.
        f'<rect x="476" y="78" width="160" height="72" rx="8" fill="{BG_PANEL}" stroke="{CYAN}" stroke-width="1.2"/>',
        f'<text x="556" y="94" text-anchor="middle" font-family="{MONO}" font-size="7.5" fill="{CYAN}" letter-spacing="0.9">CHECKER · READ-ONLY</text>',
        f'<text x="556" y="112" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{TEXT}">ros2-demo-doctor</text>',
        f'<text x="556" y="127" text-anchor="middle" font-family="{MONO}" font-size="8" fill="{MUTED}">YAML checklist</text>',
        f'<text x="556" y="139" text-anchor="middle" font-family="{MONO}" font-size="8" fill="{MUTED}">scrubbed receipt</text>',
        # Receipt node.
        f'<rect x="674" y="92" width="144" height="46" rx="8" fill="{BG_PANEL}" stroke="{GREEN}" stroke-width="1.1"/>',
        f'<text x="746" y="106" text-anchor="middle" font-family="{MONO}" font-size="7.5" fill="{GREEN}" letter-spacing="0.9">RECEIPT</text>',
        f'<text x="746" y="121" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{TEXT}">PASS · exit 0</text>',
        f'<text x="746" y="132" text-anchor="middle" font-family="{MONO}" font-size="7.5" fill="{MUTED}">MD · JSON · JUnit</text>',
        # Message packets via animateMotion (hidden under reduced motion).
        '<circle class="motion-only" r="3.4" fill="' + CYAN + '" filter="url(#glow)">'
        '<animateMotion path="M 190 82 H 232" dur="1.4s" begin="0s" repeatCount="indefinite"/></circle>',
        '<circle class="motion-only" r="3.4" fill="' + CYAN + '" filter="url(#glow)">'
        '<animateMotion path="M 410 82 C 442 82 444 113 476 113" dur="1.9s" begin="0.5s" repeatCount="indefinite"/></circle>',
        '<circle class="motion-only" r="3.2" fill="' + AMBER + '" filter="url(#glow)">'
        '<animateMotion path="M 190 144 H 232" dur="1.8s" begin="0.2s" repeatCount="indefinite"/></circle>',
        '<circle class="motion-only" r="3.2" fill="' + AMBER + '" filter="url(#glow)">'
        '<animateMotion path="M 410 144 C 442 144 444 115 476 115" dur="2.3s" begin="0.9s" repeatCount="indefinite"/></circle>',
        '<circle class="motion-only" r="3.2" fill="' + GREEN + '" filter="url(#glow)">'
        '<animateMotion path="M 636 114 H 674" dur="1.6s" begin="0.7s" repeatCount="indefinite"/></circle>',
        # Checklist heading.
        f'<text x="32" y="216" font-family="{MONO}" font-size="9.5" fill="{CYAN}" letter-spacing="1.4">ACCEPTANCE CHECKLIST · 47 UNIT TESTS</text>',
        # Animated count reel (0/14 -> 14/14), ending on "14/14 acceptance checks passed".
        f'<text x="650" y="217" font-family="{MONO}" font-size="11.5" fill="{TEXT}">acceptance checks passed</text>',
        '<g class="motion-only" clip-path="url(#countClip)">',
        '  <g>',
        '    <animateTransform attributeName="transform" type="translate" calcMode="discrete" '
        f'dur="{DURATION_S:.1f}s" repeatCount="indefinite" ',
    ]
    count_key_times = ["0"]
    for index in range(1, len(CHECKS) + 1):
        count_key_times.append(f"{(4.0 + (index - 1) * 6.0 + 2.5) / 100.0:.5f}")
    translate_values = ";".join(f"0 {0 if i == 0 else -i * 23}" for i in range(len(CHECKS) + 1))
    parts[-1] = (
        '    <animateTransform attributeName="transform" type="translate" calcMode="discrete" '
        f'values="{translate_values}" keyTimes="{";".join(count_key_times)}" '
        f'dur="{DURATION_S:.1f}s" repeatCount="indefinite"/>'
    )
    for index in range(len(CHECKS) + 1):
        parts.append(
            f'    <text x="594" y="{219 + index * 23}" font-family="{MONO}" font-size="14" '
            f'font-weight="700" fill="{GREEN}">{index}/14</text>'
        )
    parts.extend(
        [
            "  </g>",
            "</g>",
            f'<text class="reduced-static" x="594" y="219" font-family="{MONO}" font-size="14" '
            f'font-weight="700" fill="{GREEN}">14/14</text>',
        ]
    )

    # 14 checklist rows, 2 columns of 7.
    for index, label in enumerate(CHECKS):
        column = index // 7
        row = index % 7
        x = 34 + column * 406
        baseline = 240 + row * 16
        box_y = baseline - 9
        cx = x + 4.5
        cy = box_y + 4.5
        parts.append(
            f'<rect class="css-anim sq" style="animation-name:sq{index}" x="{x}" y="{box_y}" '
            f'width="9" height="9" rx="2" fill="{GREEN}"/>'
        )
        parts.append(
            f'<path class="css-anim mk" style="animation-name:mk{index}" '
            f'd="M {x + 2.2:.1f} {box_y + 4.7:.1f} L {x + 4.0:.1f} {box_y + 6.5:.1f} '
            f'L {x + 7.1:.1f} {box_y + 2.6:.1f}" fill="none" stroke="{BG_DEEP}" '
            'stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round" opacity="1"/>'
        )
        parts.append(
            f'<text x="{x + 16}" y="{baseline}" font-family="{MONO}" font-size="9.2" '
            f'fill="{TEXT}">{label}</text>'
        )

    parts.extend(
        [
            f'<line x1="32" y1="343" x2="828" y2="343" stroke="{GRID}" stroke-width="1"/>',
            f'<text x="32" y="352" font-family="{MONO}" font-size="8.5" fill="{FAINT}">exit 0 = pass · 1 = unmet checks · 2 = invalid / unevaluable</text>',
            f'<text x="828" y="352" text-anchor="end" font-family="{MONO}" font-size="8.5" fill="{FAINT}">never publishes · never calls services · never mutates graph</text>',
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
