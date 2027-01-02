#!/usr/bin/env python3
"""Generate assets/profile-loop.webp: a 15-second seamless profile loop.

Scenes (45 frames each, 12 fps, 860x340):
  1. See    - real WHU aerial tile + committed predicted-mask overlay reveal
              (remote-sensing-segmentation/docs/building_example.png crops).
  2. Move   - MuJoCo puma560.xml arm driven by poses from the real ik_arm
              RobotModel::solveIK trajectory in scripts/data/ik_trajectory.json.
  3. Create - AirSculpt tube renderer drawing scripted synthetic strokes on
              black. Labelled "synthetic demo"; no webcam, face or hand data.
  4. Run    - illustrative FleetOps anomaly trace from the real ONNX model
              outputs over a deterministic synthetic wear sweep in
              scripts/data/fleetops_trace.json. Labelled "illustration".

The main process needs Pillow only. Two helper interpreters render the real
2D/3D frames without reimplementing those engines here:
  * IK worker:      MuJoCo + numpy
  * AirSculpt work: numpy + moderngl (airsculpt package)

Auto-detected from sibling checkouts of this repository:
  ../ik_sim/.venv/bin/python      (override with IK_PYTHON)
  ../airsculpt/.venv/bin/python   (override with AIRSCULPT_PYTHON)
  ../AirSculpt                    (override with AIRSCULPT_DIR)
  ../ik_sim                       (override with IK_SIM_DIR)

Usage:
    python3 scripts/gen_profile_loop.py
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "scripts" / "data"
OUT = ROOT / "assets" / "profile-loop.webp"
WORKSPACE = ROOT.parent

PW, PH = 860, 340
RAW_H = 286
CAP_H = 54
N_SCENE = 45
FPS = 12
FRAME_MS = round(1000 / FPS)  # 83 ms -> 14.94 s for 180 frames
TOTAL_FRAMES = N_SCENE * 4

BG = (11, 15, 20)
PANEL = (13, 20, 29)
BORDER = (36, 50, 68)
GRID = (24, 35, 49)
CYAN = (0, 247, 255)
AMBER = (255, 180, 84)
TEXT = (230, 237, 243)
MUTED = (139, 155, 176)
FAINT = (91, 107, 127)
DARK = (11, 15, 20)

CAPTIONS = [
    "See — WHU building segmentation · 0.8841 test IoU",
    "Move — 6-DOF IK · 72/72 poses, max error <1e-6 m",
    "Create — AirSculpt 3D tubes · synthetic demo",
    "Run — FleetOps · 99.57% anomaly F1 (synthetic split)",
]
TAGS = ["01 · SEE", "02 · MOVE", "03 · CREATE", "04 · RUN"]
BADGES = [None, None, "synthetic demo", "illustration"]

# ---------------------------------------------------------------- utilities


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge0 == edge1:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def envelope(s: float) -> float:
    """Fade each scene through BG at both ends (frame 0 / last frame = BG)."""
    return smoothstep(0.0, 0.06, s) * (1.0 - smoothstep(0.94, 1.0, s))


def resolve_font(kind: str, weight: str) -> Path:
    names = {
        ("sans", "regular"): ["DejaVuSans.ttf", "LiberationSans-Regular.ttf"],
        ("sans", "bold"): ["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"],
        ("mono", "regular"): ["DejaVuSansMono.ttf", "LiberationMono-Regular.ttf"],
        ("mono", "bold"): ["DejaVuSansMono-Bold.ttf", "LiberationMono-Bold.ttf"],
    }[(kind, weight)]
    dirs = [
        Path("/usr/share/fonts/truetype/dejavu"),
        Path("/usr/share/fonts/truetype/liberation"),
        Path("/usr/share/fonts/dejavu"),
        Path("/usr/local/share/fonts"),
    ]
    for directory in dirs:
        for name in names:
            candidate = directory / name
            if candidate.is_file():
                return candidate
    raise FileNotFoundError(
        "No DejaVu/Liberation fonts found; install fonts-dejavu-core so the "
        "captions can be rendered"
    )


_FONT_PATHS = {
    (kind, weight): resolve_font(kind, weight)
    for kind in ("sans", "mono")
    for weight in ("regular", "bold")
}
_FONT_CACHE: dict[tuple[str, str, int], object] = {}


def font(kind: str, weight: str, size: int):
    from PIL import ImageFont

    key = (kind, weight, size)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(str(_FONT_PATHS[(kind, weight)]), size)
    return _FONT_CACHE[key]


def find_worker_python(env_name: str, candidates: list[Path], role: str) -> str:
    override = os.environ.get(env_name)
    if override:
        return override
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    raise RuntimeError(
        f"No Python interpreter with {role} found. Set {env_name} to a Python "
        f"that can import the required packages."
    )


def write_ppm(path: Path, rgb) -> None:
    """Write an (H, W, 3) uint8 RGB array as binary PPM."""
    h, w = rgb.shape[:2]
    data = rgb.astype("uint8").tobytes()
    with open(path, "wb") as handle:
        handle.write(f"P6\n{w} {h}\n255\n".encode("ascii"))
        handle.write(data)


# ----------------------------------------------------------------- workers


def worker_ik(trajectory_path: str, model_path: str, out_dir: str) -> None:
    """Render the real IK arm poses in MuJoCo to PPM frames."""
    os.environ.setdefault("MUJOCO_GL", "egl")
    import numpy as np
    import mujoco

    trajectory = json.loads(Path(trajectory_path).read_text())
    model = mujoco.MjModel.from_xml_path(model_path)
    data = mujoco.MjData(model)

    def hide(name: str) -> None:
        gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)
        if gid >= 0:
            model.geom_rgba[gid] = [0, 0, 0, 0]

    hide("ground")
    # The MJCF link4 capsule sits above the elbow joint; span elbow->wrist for
    # the visual stem, matching the storyboard render.
    gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "link4_visual")
    model.geom_pos[gid] = [0.0, 0.0, -0.15]
    model.geom_size[gid, 1] = 0.15

    steel = [0.16, 0.22, 0.30, 1.0]
    cyan = [0.10, 0.68, 0.92, 1.0]
    amber = [1.0, 0.62, 0.26, 1.0]
    for name in ("base_plate", "base_pillar"):
        model.geom_rgba[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)] = steel
    for name in (
        "link1_visual",
        "link2_visual",
        "link3_visual",
        "link4_visual",
        "link5_visual",
        "link6_visual",
    ):
        model.geom_rgba[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)] = cyan
    model.geom_rgba[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "ee_visual")] = amber
    model.vis.headlight.ambient[:] = [0.28, 0.33, 0.40]
    model.vis.headlight.diffuse[:] = [0.72, 0.78, 0.86]
    model.vis.headlight.specular[:] = [0.5, 0.6, 0.7]

    # MuJoCo MJCF joint axes carry the opposite sign on joints 2,3,5 relative
    # to the DH convention used by RobotModel::forwardKinematics. Verified by
    # forward-kinematics comparison against the solver's target positions.
    mj_signs = np.array([1.0, -1.0, -1.0, 1.0, -1.0, 1.0])
    targets = trajectory["targets"]
    poses = len(targets)
    link6_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "link6")
    ee_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "ee")
    renderer = mujoco.Renderer(model, height=RAW_H, width=PW)
    cam = mujoco.MjvCamera()
    mujoco.mjv_defaultFreeCamera(model, cam)
    cam.azimuth = 84
    cam.elevation = -11
    cam.distance = 1.0
    cam.lookat[:] = [0.33, 0.0, 0.40]

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for k in range(N_SCENE):
        s = k / (N_SCENE - 1)
        idx = int(round(smoothstep(0.0, 1.0, s) * (poses - 1)))
        entry = targets[idx]
        data.qpos[:6] = np.asarray(entry["q"], dtype=np.float64) * mj_signs
        mujoco.mj_forward(model, data)
        renderer.update_scene(data, camera=cam)
        scene = renderer.scene
        # The MJCF carries the solver's flange between link6 and ee (0.15 m)
        # without a visible stem. Draw it so the arm visibly holds the target.
        if scene.ngeom < scene.maxgeom:
            geom = scene.geoms[scene.ngeom]
            mujoco.mjv_connector(
                geom,
                mujoco.mjtGeom.mjGEOM_CAPSULE,
                0.016,
                np.asarray(data.xpos[link6_id], dtype=np.float64),
                np.asarray(data.xpos[ee_id], dtype=np.float64),
            )
            geom.rgba[:] = [0.10, 0.68, 0.92, 1.0]
            scene.ngeom += 1
        for j in range(idx + 1):
            if scene.ngeom >= scene.maxgeom:
                break
            pos = np.asarray(targets[j]["target"], dtype=np.float64)
            radius = 0.006 if j < idx else 0.022
            alpha = 0.35 if j < idx else 0.95
            mujoco.mjv_initGeom(
                scene.geoms[scene.ngeom],
                mujoco.mjtGeom.mjGEOM_SPHERE,
                np.array([radius, 0.0, 0.0]),
                pos,
                np.eye(3).flatten(),
                np.array([1.0, 0.58, 0.20, alpha], dtype=np.float32),
            )
            scene.ngeom += 1
        write_ppm(out / f"ik_{k:03d}.ppm", renderer.render())
    print(f"[ik worker] rendered {N_SCENE} frames from {poses} solver poses", flush=True)


def worker_airsculpt(airsculpt_dir: str, out_dir: str) -> None:
    """Render the scripted synthetic AirSculpt tube stroke to PPM frames."""
    from dataclasses import replace

    import numpy as np

    sys.path.insert(0, airsculpt_dir)
    from airsculpt.config import load_config
    from airsculpt.render import build_renderer
    from airsculpt.scene import SceneCamera
    from airsculpt.stroke import Sculpture, Stroke

    source = Path(airsculpt_dir)
    config = load_config(source / "config.toml")
    camera = SceneCamera(
        PW,
        RAW_H,
        world_scale=0.95,
        distance=config.render.camera_distance,
        near=config.render.camera_near,
        far=config.render.camera_far,
    )
    # Full-resolution offscreen tubes for crisp 860px output.
    render_config = replace(config.render, render_scale=1.0)

    yy, xx = np.mgrid[0:RAW_H, 0:PW].astype(np.float32)
    nx = (xx - PW * 0.5) / (PW * 0.5)
    ny = (yy - RAW_H * 0.5) / (RAW_H * 0.5)
    vignette = np.clip(1.0 - 0.45 * (nx * nx + ny * ny), 0.35, 1.0)
    bg = np.zeros((RAW_H, PW, 3), dtype=np.float32)
    # BGR array expected by AirSculpt's renderers.
    bg[..., 0] = 28.0 * vignette
    bg[..., 1] = 20.0 * vignette + 2.0
    bg[..., 2] = 15.0 * vignette + 1.0
    background = bg.astype(np.uint8)

    def to_world(xs, ys, zs):
        xy = np.column_stack([xs, ys]).astype(np.float64)
        world = camera.world_from_pixels(xy, depth_z=0.0)
        world[:, 2] += np.asarray(zs, dtype=np.float64)
        return world

    # Scripted synthetic strokes (no webcam, landmarks or face). Control
    # point sweeps match the storyboard's "synthetic demo" frame.
    u = np.linspace(0.0, 1.0, 120)
    main_world = to_world(
        122.0 + 560.0 * u,
        154.0
        + 52.0 * np.sin(2.0 * np.pi * 1.15 * u + 0.4)
        + 18.0 * np.sin(2.0 * np.pi * 2.6 * u),
        0.16 * np.sin(np.pi * u),
    )
    u2 = np.linspace(0.0, 1.0, 96)
    accent_world = to_world(
        250.0 + 250.0 * u2,
        80.0 + 30.0 * np.sin(2.0 * np.pi * 1.3 * u2 + 1.1) * (0.35 + 0.65 * u2),
        0.10 * np.sin(np.pi * u2) + 0.05,
    )

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    renderer = build_renderer(render_config)
    tips: list[list[float] | None] = []
    print(f"[airsculpt worker] renderer={renderer.name}", flush=True)
    try:
        for k in range(N_SCENE):
            s = k / (N_SCENE - 1)
            p_main = smoothstep(0.05, 0.82, s)
            p_accent = smoothstep(0.18, 0.62, s)
            scene = Sculpture()
            if p_accent > 0.0:
                count = max(2, int(round(p_accent * (len(accent_world) - 1))) + 1)
                scene.add_stroke(
                    Stroke(
                        points=accent_world[: min(count, len(accent_world))],
                        color=(0.0, 0.90, 0.96),
                        radius=config.render.tube_radius * 1.1,
                        track_id=1,
                        created_at=0.0,
                    )
                )
            tip = None
            if p_main > 0.0:
                count = max(2, int(round(p_main * (len(main_world) - 1))) + 1)
                points = main_world[: min(count, len(main_world))]
                scene.add_stroke(
                    Stroke(
                        points=points,
                        color=(1.0, 0.66, 0.24),
                        radius=config.render.tube_radius * 1.55,
                        track_id=0,
                        created_at=1.0,
                    )
                )
                projected, _ = camera.project(points[-1:])
                tip = [float(projected[0, 0]), float(projected[0, 1])]
            tips.append(tip)
            image = renderer.render(background.copy(), scene)
            # Renderer returns BGR; convert to RGB for PPM output.
            write_ppm(out / f"air_{k:03d}.ppm", image[..., ::-1])
    finally:
        renderer.close()
    (out / "air_tips.json").write_text(json.dumps(tips))
    print(f"[airsculpt worker] rendered {N_SCENE} synthetic frames", flush=True)


# ------------------------------------------------------------ raw scenes


def _overlay_with_alpha(img, layer):
    from PIL import Image

    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


_S1_CACHE: dict[str, object] = {}


def scene1_raw(s: float):
    from PIL import Image, ImageDraw, ImageFilter

    if not _S1_CACHE:
        size = 216
        tile = (
            Image.open(DATA / "whu_tile.jpg")
            .convert("RGB")
            .resize((size, size), Image.LANCZOS)
        )
        overlay = (
            Image.open(DATA / "whu_overlay.jpg")
            .convert("RGB")
            .resize((size, size), Image.LANCZOS)
        )
        _S1_CACHE.update({"size": size, "tile": tile, "overlay": overlay})

    size = int(_S1_CACHE["size"])
    tile = _S1_CACHE["tile"]
    overlay = _S1_CACHE["overlay"]
    mx, my = 44, 46
    split = int(round(size * smoothstep(0.05, 0.86, s)))

    img = Image.new("RGB", (PW, RAW_H), BG)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((26, 16, 804, 270), radius=14, fill=PANEL, outline=GRID)

    composed = tile.copy()
    if split > 0:
        composed.paste(overlay.crop((0, 0, split, size)), (0, 0))
    img.paste(composed, (mx, my))
    draw.rectangle((mx - 1, my - 1, mx + size, my + size), outline=BORDER)
    for cx, cy, sx, sy in (
        (mx - 1, my - 1, 1, 1),
        (mx + size, my - 1, -1, 1),
        (mx - 1, my + size, 1, -1),
        (mx + size, my + size, -1, -1),
    ):
        draw.line((cx, cy, cx + 12 * sx, cy), fill=CYAN, width=2)
        draw.line((cx, cy, cx, cy + 12 * sy), fill=CYAN, width=2)

    # Amber scan line / reveal front.
    sx = mx + split
    line_alpha = smoothstep(0.0, 0.05, s) * (1.0 - smoothstep(0.88, 0.98, s))
    if line_alpha > 0.01:
        glow = Image.new("RGBA", (PW, RAW_H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        ga = int(150 * line_alpha)
        gd.rectangle((sx - 5, my - 6, sx + 5, my + size + 6), fill=(255, 180, 84, ga))
        gd.rectangle(
            (sx - 2, my - 6, sx + 2, my + size + 6),
            fill=(255, 214, 150, int(255 * line_alpha)),
        )
        glow = glow.filter(ImageFilter.GaussianBlur(4))
        img = _overlay_with_alpha(img, glow)
        draw = ImageDraw.Draw(img)
        draw.line((sx, my - 8, sx, my + size + 8), fill=AMBER, width=2)
        draw.ellipse((sx - 4, my - 12, sx + 4, my - 4), fill=AMBER)

    counter_p = smoothstep(0.05, 0.82, s)
    iou_text = "0.8841" if counter_p >= 1.0 else f"{0.8841 * counter_p:.4f}"
    tx = 318
    draw.text((tx, 62), "WHU test IoU", font=font("sans", "regular", 20), fill=MUTED)
    draw.text((tx, 78), iou_text, font=font("sans", "bold", 74), fill=CYAN)
    draw.line((tx, 170, tx + 250, 170), fill=(8, 145, 160), width=2)
    draw.text((tx, 184), "phase 1 · ResNet34 U-Net", font=font("sans", "regular", 20), fill=TEXT)
    draw.text(
        (tx, 214),
        "real tile + committed predicted mask",
        font=font("sans", "regular", 17),
        fill=MUTED,
    )
    draw.text((tx, 238), "0.30 m/px · WHU example tile", font=font("sans", "regular", 17), fill=FAINT)
    return img


def scene2_raw(ik_dir: Path, k: int):
    from PIL import Image, ImageChops, ImageDraw, ImageFilter

    frame = Image.open(ik_dir / f"ik_{k:03d}.ppm").convert("RGB")
    # MuJoCo clear is black; lift the whole frame to the profile's navy.
    frame = ImageChops.add(frame, Image.new("RGB", frame.size, BG))
    # Find the amber end-effector/target blob and add a soft light glow.
    r, g, b = frame.split()
    mr = r.point(lambda v: 255 if v > 200 else 0)
    mg = g.point(lambda v: 255 if v > 90 else 0)
    mb = b.point(lambda v: 255 if v < 150 else 0)
    mask = ImageChops.multiply(ImageChops.multiply(mr, mg), mb)
    bbox = mask.getbbox()
    if bbox:
        cx = (bbox[0] + bbox[2]) / 2.0
        cy = (bbox[1] + bbox[3]) / 2.0
        glow = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        for radius, alpha in ((26, 32), (16, 70), (9, 130)):
            gd.ellipse(
                (cx - radius, cy - radius, cx + radius, cy + radius),
                fill=(255, 180, 84, alpha),
            )
        glow = glow.filter(ImageFilter.GaussianBlur(4))
        frame = _overlay_with_alpha(frame, glow)
    return frame


def scene3_raw(air_dir: Path, k: int, tips: list):
    from PIL import Image, ImageDraw, ImageFilter

    frame = Image.open(air_dir / f"air_{k:03d}.ppm").convert("RGB")
    tip = tips[k] if k < len(tips) else None
    if tip is not None:
        ex, ey = tip
        glow = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        for radius, alpha in ((22, 40), (14, 85), (8, 150), (3, 255)):
            gd.ellipse(
                (ex - radius, ey - radius, ex + radius, ey + radius),
                fill=(255, 190, 96, alpha),
            )
        glow = glow.filter(ImageFilter.GaussianBlur(2))
        frame = _overlay_with_alpha(frame, glow)
    return frame


_TRACE_CACHE: dict[str, object] = {}


def _trace():
    if not _TRACE_CACHE:
        data = json.loads((DATA / "fleetops_trace.json").read_text())
        scores = [float(v) for v in data["anomaly_score"]]
        _TRACE_CACHE.update(
            {
                "scores": scores,
                "threshold": float(data["threshold"]),
                "max_score": float(data["max_score"]),
                "peak_i": max(range(len(scores)), key=lambda i: scores[i]),
                "n": len(scores),
            }
        )
    return _TRACE_CACHE


def _dashed_line(draw, x0, y, x1, color, width=2, dash=7, gap=6):
    x = x0
    while x < x1:
        draw.line((x, y, min(x + dash, x1), y), fill=color, width=width)
        x += dash + gap


def _trace_geometry():
    from PIL import Image

    tr = _trace()
    scores = tr["scores"]
    n = tr["n"]
    px0, px1, py0, py1 = 74, 806, 62, 230

    def x_of(i_float: float) -> float:
        return px0 + (px1 - px0) * i_float / (n - 1)

    def y_of(score: float) -> float:
        score = max(0.0, min(1.0, score))
        return py1 - (py1 - py0) * score

    return px0, px1, py0, py1, x_of, y_of


def _visible_trace(r: float):
    """Return visible polyline as list of (i_float, score)."""
    tr = _trace()
    scores = tr["scores"]
    n = tr["n"]
    pos = max(0.0, min(1.0, r)) * (n - 1)
    full = int(math.floor(pos))
    pts = [(float(i), scores[i]) for i in range(full + 1)]
    frac = pos - full
    if frac > 1e-9 and full + 1 < n:
        score = scores[full] + (scores[full + 1] - scores[full]) * frac
        pts.append((full + frac, score))
    return pts


def scene4_raw(s: float):
    from PIL import Image, ImageDraw, ImageFilter

    tr = _trace()
    scores = tr["scores"]
    threshold = tr["threshold"]
    peak_i = tr["peak_i"]
    n = tr["n"]
    px0, px1, py0, py1, x_of, y_of = _trace_geometry()

    img = Image.new("RGB", (PW, RAW_H), BG)
    chart_alpha = 1.0 - smoothstep(0.86, 0.96, s)
    reveal = smoothstep(0.045, 0.82, s)

    if chart_alpha > 0.005:
        # Static chart panel on a transparent layer so the collapse can fade it.
        layer = Image.new("RGBA", (PW, RAW_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rounded_rectangle((22, 14, 838, 270), radius=14, fill=PANEL + (255,), outline=GRID + (255,), width=1)
        for val, label in ((0.0, "0"), (0.25, "0.25"), (0.5, "0.5"), (0.75, "0.75"), (1.0, "1.0")):
            yy = int(round(y_of(val)))
            d.line((px0, yy, px1, yy), fill=GRID + (255,), width=1)
            d.text((px0 - 8, yy - 8), label, font=font("mono", "regular", 13), fill=FAINT + (255,), anchor="ra")
        for i in range(0, n, 14):
            xx = int(round(x_of(i)))
            d.line((xx, py0, xx, py1), fill=GRID + (255,), width=1)
        d.text((px0 + 4, py0 + 8), "anomaly probability", font=font("mono", "regular", 14), fill=MUTED + (255,))
        d.text((px1, 250), "wear →", font=font("mono", "regular", 14), fill=FAINT + (255,), anchor="ra")
        d.text(
            (px0, 250),
            "synthetic telemetry sweep · anomaly_model.onnx",
            font=font("mono", "regular", 14),
            fill=FAINT + (255,),
        )
        ty = y_of(threshold)
        _dashed_line(d, px0, int(round(ty)), px1, (180, 128, 62, 255), width=2)
        d.text(
            (px1, int(round(ty)) - 8),
            f"threshold {threshold:.2f}",
            font=font("mono", "regular", 13),
            fill=AMBER + (255,),
            anchor="rb",
        )

        # Visible trace up to the amber light head.
        vis = _visible_trace(reveal)
        if len(vis) >= 2:
            vis_px = [(x_of(i), y_of(score)) for i, score in vis]
            # amber fill above threshold runs
            runs: list[list[tuple[float, float]]] = []
            cur: list[tuple[float, float]] = []
            for idx, (i_val, score) in enumerate(vis):
                if score >= threshold:
                    if not cur and idx > 0:
                        prev_i, prev_score = vis[idx - 1]
                        frac = (threshold - prev_score) / (score - prev_score) if score != prev_score else 0.0
                        cur.append((x_of(prev_i + (i_val - prev_i) * frac), ty))
                    cur.append((x_of(i_val), y_of(score)))
                elif cur:
                    prev_i, prev_score = vis[idx - 1]
                    frac = (threshold - prev_score) / (score - prev_score) if score != prev_score else 0.0
                    cur.append((x_of(prev_i + (i_val - prev_i) * frac), ty))
                    runs.append(cur)
                    cur = []
            if cur:
                # Close the last run with a crossing if the light is mid-spike.
                cur.append((x_of(vis[-1][0]), ty))
                runs.append(cur)
            fill_layer = Image.new("RGBA", (PW, RAW_H), (0, 0, 0, 0))
            fd = ImageDraw.Draw(fill_layer)
            for run in runs:
                if len(run) >= 3:
                    poly = run + [(run[-1][0], ty), (run[0][0], ty)]
                    fd.polygon(poly, fill=(255, 180, 84, 68))
            layer = Image.alpha_composite(layer, fill_layer)
            d = ImageDraw.Draw(layer)
            # glow once across visible trace
            glow = Image.new("RGBA", (PW, RAW_H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            gd.line(vis_px, fill=(0, 247, 255, 140), width=6, joint="curve")
            glow = glow.filter(ImageFilter.GaussianBlur(3))
            layer = Image.alpha_composite(layer, glow)
            d = ImageDraw.Draw(layer)
            for j in range(len(vis) - 1):
                score0 = vis[j][1]
                score1 = vis[j + 1][1]
                color = AMBER if (score0 >= threshold or score1 >= threshold) else CYAN
                d.line(
                    (vis_px[j][0], vis_px[j][1], vis_px[j + 1][0], vis_px[j + 1][1]),
                    fill=color + (255,),
                    width=3,
                )
            # Peak marker once the light passes it.
            peak_frac = peak_i / (n - 1)
            peak_alpha = smoothstep(peak_frac, peak_frac + 0.04, reveal)
            if peak_alpha > 0.01:
                pxx, pyy = x_of(peak_i), y_of(scores[peak_i])
                pglow = Image.new("RGBA", (PW, RAW_H), (0, 0, 0, 0))
                pgd = ImageDraw.Draw(pglow)
                pgd.ellipse(
                    (pxx - 15, pyy - 15, pxx + 15, pyy + 15),
                    fill=(255, 180, 84, int(150 * peak_alpha)),
                )
                pglow = pglow.filter(ImageFilter.GaussianBlur(5))
                layer = Image.alpha_composite(layer, pglow)
                d = ImageDraw.Draw(layer)
                d.ellipse(
                    (pxx - 6, pyy - 6, pxx + 6, pyy + 6),
                    fill=AMBER + (int(255 * peak_alpha),),
                    outline=(255, 238, 210, int(255 * peak_alpha)),
                    width=2,
                )
                d.text(
                    (pxx + 12, pyy - 2),
                    f"{tr['max_score']:.3f}",
                    font=font("mono", "bold", 15),
                    fill=AMBER + (int(255 * peak_alpha),),
                    anchor="lm",
                )
        # apply chart fade for the collapse phase
        if chart_alpha < 0.999:
            alpha = layer.getchannel("A").point(lambda a: int(a * chart_alpha))
            layer.putalpha(alpha)
        img = _overlay_with_alpha(img, layer)

    # Leading amber light + tube-to-trace flattening ribbon.
    if 0.045 < s < 0.86 and reveal > 0.0:
        vis = _visible_trace(reveal)
        if vis:
            head_i, head_score = vis[-1]
            hx, hy = x_of(head_i), y_of(head_score)
            # thick amber ribbon over the last ~28 px of trace, fading behind
            tail = [(x_of(i), y_of(sc)) for i, sc in vis if x_of(i) >= hx - 30]
            if len(tail) >= 2:
                layer = Image.new("RGBA", (PW, RAW_H), (0, 0, 0, 0))
                d = ImageDraw.Draw(layer)
                d.line(tail, fill=(255, 180, 84, 105), width=9, joint="curve")
                d.line(tail, fill=(255, 205, 130, 175), width=5, joint="curve")
                layer = layer.filter(ImageFilter.GaussianBlur(1.5))
                img = _overlay_with_alpha(img, layer)
            glow = Image.new("RGBA", (PW, RAW_H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            for radius, alpha in ((20, 45), (12, 100), (6, 180), (2, 255)):
                gd.ellipse(
                    (hx - radius, hy - radius, hx + radius, hy + radius),
                    fill=(255, 200, 120, alpha),
                )
            glow = glow.filter(ImageFilter.GaussianBlur(2))
            img = _overlay_with_alpha(img, glow)

    # Collapse: morph the trace into the vertical amber scan line at x=44,
    # y=46..262 (the exact opening scan line of scene 1).
    collapse = smoothstep(0.86, 0.97, s)
    if collapse > 0.0:
        layer = Image.new("RGBA", (PW, RAW_H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(layer)
        morph: list[tuple[float, float]] = []
        for i in range(n):
            x0, y0 = x_of(i), y_of(scores[i])
            x1 = 44.0
            y1 = 46.0 + (262.0 - 46.0) * i / (n - 1)
            morph.append((x0 + (x1 - x0) * collapse, y0 + (y1 - y0) * collapse))
        # Fade the morph line with the global envelope; the final frame is BG.
        ga = int(150 * (1.0 - collapse * 0.35))
        gd.line(morph, fill=(255, 180, 84, ga), width=6, joint="curve")
        layer = layer.filter(ImageFilter.GaussianBlur(3))
        img = _overlay_with_alpha(img, layer)
        d = ImageDraw.Draw(img)
        d.line(morph, fill=AMBER, width=2, joint="curve")
        mx, my = morph[0]
        d.ellipse((mx - 4, my - 8, mx + 4, my), fill=AMBER)
    return img


# --------------------------------------------------------------- chrome


def rounded_tag(img, xy, text, fg, bg):
    from PIL import ImageDraw

    d = ImageDraw.Draw(img)
    f = font("mono", "bold", 17)
    tw = int(d.textlength(text, font=f))
    w, h = tw + 22, 17 + 10
    x, y = xy
    d.rounded_rectangle((x, y, x + w, y + h), radius=8, fill=bg)
    d.text((x + 11, y + 4), text, font=f, fill=fg)


def add_chrome(raw, index: int):
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (PW, PH), PANEL)
    img.paste(raw.convert("RGB"), (0, 0))
    rounded_tag(img, (20, 14), TAGS[index], CYAN, (11, 15, 20))
    badge = BADGES[index]
    if badge:
        d = ImageDraw.Draw(img)
        f = font("sans", "bold", 16)
        tw = int(d.textlength(badge, font=f))
        w = tw + 22
        x0 = PW - 22 - w
        d.rounded_rectangle((x0, 12, PW - 22, 42), radius=9, fill=AMBER)
        d.text((x0 + 11, 18), badge, font=f, fill=DARK)
    d = ImageDraw.Draw(img)
    d.rectangle((0, RAW_H, PW, PH), fill=PANEL)
    d.line((0, RAW_H, PW, RAW_H), fill=BORDER, width=1)
    d.rectangle((20, RAW_H + 13, 24, PH - 13), fill=AMBER)
    caption = CAPTIONS[index]
    size = 25
    fnt = font("sans", "bold", size)
    max_w = PW - 40 - 44
    while d.textlength(caption, font=fnt) > max_w and size > 16:
        size -= 1
        fnt = font("sans", "bold", size)
    d.text((40, RAW_H + CAP_H // 2 - 1), caption, font=fnt, fill=TEXT, anchor="lm")
    return img


# ---------------------------------------------------------------- driver


def locate_paths() -> dict[str, Path | str]:
    ik_sim_dir = Path(os.environ.get("IK_SIM_DIR", WORKSPACE / "ik_sim"))
    airsculpt_dir = Path(os.environ.get("AIRSCULPT_DIR", WORKSPACE / "AirSculpt"))
    model_path = ik_sim_dir / "models" / "puma560.xml"
    if not model_path.is_file():
        raise FileNotFoundError(
            f"MuJoCo model not found at {model_path}; set IK_SIM_DIR to the ik_sim checkout"
        )
    if not (airsculpt_dir / "airsculpt" / "tube.py").is_file():
        raise FileNotFoundError(
            f"AirSculpt package not found at {airsculpt_dir}; set AIRSCULPT_DIR"
        )
    ik_python = find_worker_python(
        "IK_PYTHON",
        [WORKSPACE / "ik_sim" / ".venv" / "bin" / "python"],
        "MuJoCo + numpy",
    )
    air_python = find_worker_python(
        "AIRSCULPT_PYTHON",
        [
            WORKSPACE / "airsculpt" / ".venv" / "bin" / "python",
            WORKSPACE / "AirSculpt" / ".venv" / "bin" / "python",
        ],
        "numpy + moderngl + airsculpt",
    )
    return {
        "ik_sim_dir": ik_sim_dir,
        "airsculpt_dir": airsculpt_dir,
        "model_path": model_path,
        "ik_python": ik_python,
        "air_python": air_python,
    }


def run_workers(paths: dict[str, Path | str], tmp: Path) -> tuple[Path, Path, list]:
    ik_dir = tmp / "ik"
    air_dir = tmp / "air"
    script = str(Path(__file__).resolve())
    env = os.environ.copy()
    env.setdefault("MUJOCO_GL", "egl")
    subprocess.run(
        [
            str(paths["ik_python"]),
            script,
            "--worker-ik",
            str(DATA / "ik_trajectory.json"),
            str(paths["model_path"]),
            str(ik_dir),
        ],
        check=True,
        env=env,
    )
    subprocess.run(
        [
            str(paths["air_python"]),
            script,
            "--worker-airsculpt",
            str(paths["airsculpt_dir"]),
            str(air_dir),
        ],
        check=True,
        env=env,
    )
    tips = json.loads((air_dir / "air_tips.json").read_text())
    return ik_dir, air_dir, tips


def build_frames(ik_dir: Path, air_dir: Path, tips: list):
    from PIL import Image, ImageChops

    frames = []
    for index in range(4):
        for k in range(N_SCENE):
            s = k / (N_SCENE - 1)
            if index == 0:
                raw = scene1_raw(s)
            elif index == 1:
                raw = scene2_raw(ik_dir, k)
            elif index == 2:
                raw = scene3_raw(air_dir, k, tips)
            else:
                raw = scene4_raw(s)
            frame = add_chrome(raw, index)
            alpha = envelope(s)
            if alpha < 0.9999:
                base = Image.new("RGB", (PW, PH), BG)
                frame = Image.blend(base, frame, alpha)
            frames.append(frame)
    # Guarantee the loop seam: first and last frames are the same pure navy.
    assert frames[0].tobytes() == frames[-1].tobytes(), "loop seam frames differ"
    return frames


def save_webp(frames, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # 83, 83, 84 ms repeats sum to exactly 15.000 s over 180 frames.
    durations = [83, 83, 84] * (len(frames) // 3)
    if len(durations) < len(frames):
        durations.append(83)
    frames[0].save(
        out_path,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        lossless=True,
        quality=80,
        method=6,
        minimize_size=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker-ik", nargs=3, metavar=("TRAJECTORY", "MODEL", "OUT_DIR"))
    parser.add_argument("--worker-airsculpt", nargs=2, metavar=("AIRCULPT_DIR", "OUT_DIR"))
    args = parser.parse_args()
    if args.worker_ik:
        worker_ik(*args.worker_ik)
        return 0
    if args.worker_airsculpt:
        worker_airsculpt(*args.worker_airsculpt)
        return 0

    from PIL import Image

    paths = locate_paths()
    with tempfile.TemporaryDirectory(prefix="profile-loop-") as tmp_name:
        tmp = Path(tmp_name)
        ik_dir, air_dir, tips = run_workers(paths, tmp)
        frames = build_frames(ik_dir, air_dir, tips)
        save_webp(frames, OUT)
    size = OUT.stat().st_size
    im = Image.open(OUT)
    print(
        f"wrote {OUT} ({size / 1024:.0f} KiB, {im.n_frames} frames, "
        f"{im.info.get('duration')} ms/frame, loop={im.info.get('loop')}, "
        f"{im.size[0]}x{im.size[1]})"
    )
    if size >= 8 * 1024 * 1024:
        print("ERROR: asset exceeds 8 MB", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
