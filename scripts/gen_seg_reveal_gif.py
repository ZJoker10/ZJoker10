#!/usr/bin/env python3
"""Generate assets/seg-reveal.gif from the real WHU segmentation panels.

Frames are drawn deterministically from scripts/data/whu_tile.jpg (input RGB)
and scripts/data/whu_overlay.jpg (predicted building overlay), both cropped
from the phase-1 figure in the remote-sensing-segmentation project. The mask
sweeps left to right while the counter eases to the reported 0.884 test IoU.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "scripts" / "data"
OUT = ROOT / "assets" / "seg-reveal.gif"

WIDTH, HEIGHT = 860, 280
TILE_X, TILE_Y, TILE_SIZE = 44, 46, 200
FRAMES = 48
FRAME_MS = 120
SWEEP_END = 34

BG_DEEP = (11, 15, 20)
BG_INSET = (13, 20, 29)
BORDER = (36, 50, 68)
GRID = (24, 35, 49)
CYAN = (0, 247, 255)
AMBER = (255, 180, 84)
TEXT = (230, 237, 243)
MUTED = (139, 155, 176)
FAINT = (91, 107, 127)

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
if not FONT_DIR.exists():
    FONT_DIR = Path("/usr/share/fonts/dejavu")


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / name), size)


def _rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return mask


def main() -> None:
    tile = Image.open(DATA / "whu_tile.jpg").convert("RGB").resize(
        (TILE_SIZE, TILE_SIZE), Image.Resampling.LANCZOS
    )
    overlay = Image.open(DATA / "whu_overlay.jpg").convert("RGB").resize(
        (TILE_SIZE, TILE_SIZE), Image.Resampling.LANCZOS
    )
    mask = _rounded_mask((TILE_SIZE, TILE_SIZE), 8)
    mono_small = _font("DejaVuSansMono.ttf", 13)
    mono_tiny = _font("DejaVuSansMono.ttf", 11)
    mono_bold = _font("DejaVuSansMono-Bold.ttf", 54)
    sans_bold = _font("DejaVuSans-Bold.ttf", 22)

    frames: list[Image.Image] = []
    for index in range(FRAMES):
        if index <= SWEEP_END:
            progress = index / SWEEP_END
        else:
            progress = 1.0
        reveal = int(round(TILE_SIZE * progress))
        counter_value = 0.884 * (1.0 - (1.0 - progress) ** 2)

        frame = Image.new("RGB", (WIDTH, HEIGHT), BG_DEEP)
        draw = ImageDraw.Draw(frame)
        draw.rounded_rectangle((8, 8, WIDTH - 9, HEIGHT - 9), radius=8, fill=BG_INSET, outline=GRID)
        for x in range(28, WIDTH - 28, 48):
            draw.line((x, 18, x, HEIGHT - 18), fill=GRID)
        for y in range(28, HEIGHT - 28, 48):
            draw.line((18, y, WIDTH - 18, y), fill=GRID)
        draw.rounded_rectangle((1, 1, WIDTH - 2, HEIGHT - 2), radius=14, outline=BORDER)

        # Tile: base image + revealed predicted overlay, clipped to a rounded rect.
        tile_canvas = tile.copy()
        if reveal > 0:
            tile_canvas.paste(overlay.crop((0, 0, reveal, TILE_SIZE)), (0, 0))
        frame.paste(tile_canvas, (TILE_X, TILE_Y), mask)
        draw.rounded_rectangle(
            (TILE_X - 1, TILE_Y - 1, TILE_X + TILE_SIZE, TILE_Y + TILE_SIZE),
            radius=9,
            outline=BORDER,
        )
        if 0 < reveal < TILE_SIZE:
            scan_x = TILE_X + reveal
            draw.line((scan_x, TILE_Y, scan_x, TILE_Y + TILE_SIZE), fill=CYAN, width=2)
            draw.line((scan_x - 3, TILE_Y, scan_x - 3, TILE_Y + TILE_SIZE), fill=(0, 120, 132), width=1)

        # Text panel.
        text_x = 300
        draw.text((text_x, 54), "WHU BUILDING SEGMENTATION", font=sans_bold, fill=TEXT)
        draw.text(
            (text_x, 86),
            "predicted mask overlay · real test tile",
            font=mono_small,
            fill=MUTED,
        )
        draw.rounded_rectangle((text_x - 4, 118, text_x + 250, 204), radius=8, fill=BG_DEEP, outline=BORDER)
        metric_text = f"{counter_value:.3f}"
        draw.text((text_x + 10, 130), metric_text, font=mono_bold, fill=CYAN)
        draw.text((text_x + 174, 172), "test IoU", font=mono_small, fill=AMBER)
        draw.text((text_x, 222), "ResNet34 U-Net · 512 px tiles · 2,416 test tiles", font=mono_tiny, fill=MUTED)
        draw.text((text_x, 242), "remote-sensing-segmentation", font=mono_tiny, fill=FAINT)
        frames.append(frame)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        OUT,
        save_all=True,
        append_images=frames[1:],
        duration=FRAME_MS,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes, {len(frames)} frames)")


if __name__ == "__main__":
    main()
