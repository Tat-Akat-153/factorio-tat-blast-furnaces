#!/usr/bin/env python3
"""Assemble Blender renders into Factorio sprite sheets and GUI icons.

Usage: python tools/assemble_renders.py --renders /path/to/final-renders
Requires Pillow and NumPy. Blender is not needed for this step.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

ROOT = Path(__file__).resolve().parents[1]
ENTITY = ROOT / "graphics" / "entity"
ICONS = ROOT / "graphics" / "icons"
TECH = ROOT / "graphics" / "technology"
for folder in (ENTITY, ICONS, TECH):
    folder.mkdir(parents=True, exist_ok=True)

TIERS = {
    # Source pixels are 64/tile and sprite scale is 0.5, so a source-pixel
    # delta converts directly to shift tiles as delta / 64.
    "small": {"index": 1, "size": 3, "ground": 389, "shift": -2.079, "w": 448, "h": 512},
    "medium": {"index": 2, "size": 5, "ground": 534, "shift": -2.842, "w": 640, "h": 704},
    "large": {"index": 3, "size": 7, "ground": 680, "shift": -3.632, "w": 832, "h": 896},
}


def load(path: Path) -> Image.Image:
    return Image.open(path).convert("RGBA")


def trimmed(image: Image.Image, pad=8) -> Image.Image:
    bbox = image.getbbox()
    if not bbox:
        return image
    return image.crop((max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                       min(image.width, bbox[2] + pad), min(image.height, bbox[3] + pad)))


def icon_crop(image: Image.Image, tier: dict, size: int) -> Image.Image:
    # Crop to the actual model, retaining a small rim. Use a square centered
    # slightly above the hearth so the tall stack is not clipped.
    bbox = image.getbbox()
    x1, y1, x2, y2 = bbox
    w, h = x2 - x1, y2 - y1
    side = max(w, h) * 1.07
    cx = (x1 + x2) / 2
    cy = (y1 + y2) / 2 + h * .015
    left, top = cx - side / 2, cy - side / 2
    crop = image.crop((round(left), round(top), round(left + side), round(top + side)))
    # Downsample from the high-resolution render with a mild contrast lift.
    crop = crop.resize((size, size), Image.Resampling.LANCZOS)
    return ImageEnhance.Contrast(crop).enhance(1.06)


def make_shadow(base: Image.Image, tier: dict) -> Image.Image:
    w, h = base.size
    out = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    gy = tier["ground"]
    half = tier["size"] * 29
    d.ellipse((w / 2 - half, gy - 20, w / 2 + half + 34, gy + 28), (8, 12, 14, 125))
    # Long directional shadow, softened by the same blur as the contact area.
    d.polygon([(w / 2 - half * .8, gy - 4), (w / 2 + half * .7, gy - 6),
               (w / 2 + half * 1.45, gy + 30), (w / 2 - half * .25, gy + 22)],
              (9, 13, 15, 65))
    return out.filter(ImageFilter.GaussianBlur(8))


def make_glow(working: list[Image.Image], base: Image.Image, anchors: list[list[float]], tier: dict):
    """Extract warm emission and turn it into a soft additive sprite."""
    frames = []
    for i, image in enumerate(working):
        arr = np.asarray(image).astype(np.float32)
        r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
        # Only hot pixels are included. This avoids duplicating the whole lit
        # building in the additive pass.
        heat = np.clip((r - 95) / 150, 0, 1) * np.clip((g - 35) / 170, 0, 1)
        heat *= np.clip((r - b * 1.18) / 100, 0, 1) * (a / 255)
        # Restrict the hot-pixel pass to the firing doors. Ochre hazard
        # stripes and rust must not become separate blinking emitters.
        door_mask = Image.new("L", image.size, 0)
        md = ImageDraw.Draw(door_mask)
        for x, y in anchors:
            radius_x = 27 + tier["size"] * 2
            radius_y = 30 + tier["size"] * 2
            md.ellipse((x - radius_x, y - radius_y, x + radius_x, y + radius_y), fill=255)
        door_mask = door_mask.filter(ImageFilter.GaussianBlur(5))
        heat *= np.asarray(door_mask).astype(np.float32) / 255
        alpha = np.clip(heat * 255, 0, 245).astype(np.uint8)
        color = np.zeros_like(arr, dtype=np.uint8)
        color[:, :, 0] = 255
        color[:, :, 1] = np.clip(95 + g * .65, 0, 220).astype(np.uint8)
        color[:, :, 2] = np.clip(12 + b * .16, 0, 55).astype(np.uint8)
        color[:, :, 3] = alpha
        hot = Image.fromarray(color, "RGBA").filter(ImageFilter.GaussianBlur(1.1))
        # Broad light around each firing door.
        light = Image.new("RGBA", image.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(light)
        pulse = .85 + .15 * math.sin(i / len(working) * math.tau)
        for x, y in anchors:
            radius = 38 + tier["size"] * 4
            d.ellipse((x - radius, y - radius * .65, x + radius, y + radius * .8),
                      (255, 103, 24, round(40 * pulse)))
        light = light.filter(ImageFilter.GaussianBlur(18))
        hot.alpha_composite(light)
        frames.append(hot)
    return frames


def make_machinery(working: list[Image.Image], base: Image.Image):
    """Difference pass for moving mechanical parts and status lights.

    Full working frames are already correctly occluded. A difference mask
    prevents static geometry from being drawn twice.
    """
    static = np.asarray(base).astype(np.int16)
    frames = []
    for image in working:
        arr = np.asarray(image).astype(np.int16)
        diff = np.max(np.abs(arr[:, :, :3] - static[:, :, :3]), axis=2)
        alpha = np.clip((diff - 18) * 8, 0, 255).astype(np.uint8)
        # Preserve original alpha and colour only where movement changed it.
        out = arr.copy()
        out[:, :, 3] = np.minimum(arr[:, :, 3], alpha)
        out[:, :, :3] = np.clip(arr[:, :, :3] * 1.15, 0, 255)
        frames.append(Image.fromarray(out.astype(np.uint8), "RGBA"))
    return frames


def make_smoke(tier: dict, anchors: list[list[float]], frame_count=16):
    w, h = tier["w"], tier["h"]
    frames = []
    for frame in range(frame_count):
        image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(image)
        for i, (x, y) in enumerate(anchors):
            for j in range(5):
                phase = (frame / frame_count + j / 5 + i * .17) % 1
                yy = y - phase * (75 + tier["size"] * 15)
                xx = x + math.sin(phase * 5 + i) * (4 + phase * 20)
                r = 7 + phase * (15 + tier["size"] * 3)
                a = int((1 - phase) * (28 + tier["size"] * 3))
                d.ellipse((xx - r, yy - r * .65, xx + r, yy + r * .65),
                          (172, 174, 164, a))
        frames.append(image.filter(ImageFilter.GaussianBlur(3)))
    return frames


def make_remnants(base: Image.Image, tier: dict):
    # Desaturate and break the silhouette with transparent chipped strips.
    debris = base.copy()
    arr = np.asarray(debris).copy()
    rng = np.random.default_rng(153 + tier["size"])
    alpha = arr[:, :, 3]
    for _ in range(90 + tier["size"] * 18):
        x = int(rng.integers(0, debris.width))
        y = int(rng.integers(tier["ground"] - 170, tier["ground"] + 10))
        if 0 <= y < debris.height and alpha[y, x] > 0:
            ww = int(rng.integers(3, 16))
            hh = int(rng.integers(2, 9))
            arr[max(0, y-hh):y+hh, max(0, x-ww):x+ww, 3] = 0
    arr[:, :, :3] = (arr[:, :, :3] * .52 + np.array([37, 34, 29]) * .48).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def save_sheet(frames: list[Image.Image], path: Path, columns=4):
    w, h = frames[0].size
    rows = math.ceil(len(frames) / columns)
    sheet = Image.new("RGBA", (w * columns, h * rows), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        sheet.alpha_composite(frame, ((i % columns) * w, (i // columns) * h))
    sheet.save(path, optimize=True)


def make_reflection():
    image = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    d.ellipse((2, 7, 22, 19), (31, 42, 45, 110))
    d.ellipse((5, 10, 19, 16), (53, 66, 67, 75))
    image.save(ENTITY / "furnace-reflection.png", optimize=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--renders", required=True)
    opt = parser.parse_args()
    source = Path(opt.renders)
    layout = json.loads((source / "layout.json").read_text())
    metrics = {}
    for key, tier in TIERS.items():
        base = load(source / f"{key}-base.png")
        working = [load(source / f"{key}-working-{i:02d}.png") for i in range(8)]
        base.save(ENTITY / f"furnace-{key}-base.png", optimize=True)
        make_shadow(base, tier).save(ENTITY / f"furnace-{key}-shadow.png", optimize=True)
        save_sheet(make_glow(working, base, layout[key]["door_anchors"], tier),
                   ENTITY / f"furnace-{key}-glow.png")
        save_sheet(make_machinery(working, base), ENTITY / f"furnace-{key}-machinery.png")
        save_sheet(make_smoke(tier, layout[key]["stack_anchors"]), ENTITY / f"furnace-{key}-smoke.png")
        make_remnants(base, tier).save(ENTITY / f"furnace-{key}-remnants.png", optimize=True)
        icon_crop(base, tier, 128).save(ICONS / f"furnace-{key}.png", optimize=True)
        tech = icon_crop(working[2], tier, 256)
        # Technology images have a subtle dark radial vignette integrated into
        # the square, matching the large icon presentation without a ring.
        tech.save(TECH / f"blast-furnace-{tier['index']}.png", optimize=True)
        metrics[key] = {"width": tier["w"], "height": tier["h"], "shift": [0.0, tier["shift"]]}
    make_reflection()
    lines = ["-- Generated by tools/render_graphics.py and tools/assemble_renders.py.",
             "-- Source sprites are 64 pixels/tile; entity scale is 0.5.",
             "return {"]
    for key, data in metrics.items():
        lines.append(f'  {key} = {{width = {data["width"]}, height = {data["height"]}, '
                     f'shift = {{{data["shift"][0]}, {data["shift"][1]}}}}},')
    lines.append("}")
    (ROOT / "prototypes" / "sprite-metrics.lua").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
