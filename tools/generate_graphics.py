#!/usr/bin/env python3
"""Generate all original raster graphics for Tat's Blast Furnaces.

Requires Pillow. Players do not need Python or Pillow: generated PNGs ship in the mod.
All artwork is procedural; no Factorio raster assets are copied or recoloured.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Iterable, Sequence

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
ENTITY = ROOT / "graphics" / "entity"
ICONS = ROOT / "graphics" / "icons"
TECH = ROOT / "graphics" / "technology"
for directory in (ENTITY, ICONS, TECH):
    directory.mkdir(parents=True, exist_ok=True)

SS = 2
Point = tuple[float, float]
Color = tuple[int, int, int] | tuple[int, int, int, int]

TIERS = {
    "small": {"size": 3, "w": 256, "h": 320, "shift_y": -8, "stacks": 1, "accent": (205, 126, 57), "trim": (111, 137, 145)},
    "medium": {"size": 5, "w": 384, "h": 448, "shift_y": -16, "stacks": 2, "accent": (232, 145, 54), "trim": (91, 139, 157)},
    "large": {"size": 7, "w": 512, "h": 576, "shift_y": -24, "stacks": 3, "accent": (255, 166, 55), "trim": (151, 124, 77)},
}


class Painter:
    def __init__(self, width: int, height: int, scale: int = SS):
        self.scale = scale
        self.image = Image.new("RGBA", (round(width * scale), round(height * scale)), (0, 0, 0, 0))
        self.draw = ImageDraw.Draw(self.image)

    def box(self, xy: Sequence[float], fill: Color, outline: Color | None = None, width: float = 1):
        xy = tuple(round(v * self.scale) for v in xy)
        self.draw.rounded_rectangle(xy, radius=0, fill=fill, outline=outline, width=max(1, round(width * self.scale)))

    def round(self, xy: Sequence[float], radius: float, fill: Color, outline: Color | None = None, width: float = 1):
        xy = tuple(round(v * self.scale) for v in xy)
        self.draw.rounded_rectangle(xy, radius=round(radius * self.scale), fill=fill, outline=outline, width=max(1, round(width * self.scale)))

    def poly(self, points: Iterable[Point], fill: Color, outline: Color | None = None, width: float = 1):
        points = [(round(x * self.scale), round(y * self.scale)) for x, y in points]
        self.draw.polygon(points, fill=fill)
        if outline:
            self.draw.line(points + [points[0]], fill=outline, width=max(1, round(width * self.scale)), joint="curve")

    def line(self, points: Iterable[Point], fill: Color, width: float = 1):
        points = [(round(x * self.scale), round(y * self.scale)) for x, y in points]
        self.draw.line(points, fill=fill, width=max(1, round(width * self.scale)), joint="curve")

    def ellipse(self, xy: Sequence[float], fill: Color, outline: Color | None = None, width: float = 1):
        xy = tuple(round(v * self.scale) for v in xy)
        self.draw.ellipse(xy, fill=fill, outline=outline, width=max(1, round(width * self.scale)))

    def arc(self, xy: Sequence[float], start: float, end: float, fill: Color, width: float = 1):
        xy = tuple(round(v * self.scale) for v in xy)
        self.draw.arc(xy, start, end, fill=fill, width=max(1, round(width * self.scale)))

    def text_ticks(self, x: float, y: float, count: int, color: Color, spacing: float = 8):
        for i in range(count):
            h = 5 if i % 2 else 8
            self.line([(x + i * spacing, y), (x + i * spacing, y + h)], color, 1)

    def finish(self, width: int, height: int) -> Image.Image:
        return self.image.resize((width, height), Image.Resampling.LANCZOS)


def shade(color: Color, factor: float, alpha: int | None = None) -> Color:
    rgb = tuple(max(0, min(255, round(c * factor))) for c in color[:3])
    a = alpha if alpha is not None else (color[3] if len(color) > 3 else 255)
    return (*rgb, a)


def rivets(p: Painter, x1: float, y1: float, x2: float, y2: float, step: float = 18, color=(157, 171, 171)):
    x = x1
    while x <= x2 + 0.1:
        for y in (y1, y2):
            p.ellipse((x - 1.7, y - 1.7, x + 1.7, y + 1.7), (28, 33, 35, 255))
            p.ellipse((x - 1.0, y - 1.2, x + 0.8, y + 0.7), shade(color, 0.85))
        x += step


def panel(p: Painter, x1: float, y1: float, x2: float, y2: float, base: Color, vertical=False):
    p.round((x1 - 2, y1 - 2, x2 + 2, y2 + 2), 3, (20, 25, 27, 255))
    if vertical:
        steps = max(1, int(x2 - x1))
        for i in range(steps):
            f = 0.78 + 0.30 * math.sin(math.pi * i / steps) + 0.08 * (i / steps)
            p.line([(x1 + i, y1), (x1 + i, y2)], shade(base, f), 1.2)
    else:
        steps = max(1, int(y2 - y1))
        for i in range(steps):
            f = 1.12 - 0.36 * (i / steps)
            p.line([(x1, y1 + i), (x2, y1 + i)], shade(base, f), 1.2)
    p.line([(x1 + 2, y1 + 2), (x2 - 2, y1 + 2)], shade(base, 1.4), 1.4)
    p.line([(x1 + 2, y2 - 2), (x2 - 2, y2 - 2)], shade(base, 0.5), 2)


def pipe(p: Painter, points: Sequence[Point], width: float = 13, color=(83, 96, 99)):
    p.line(points, (19, 24, 26, 255), width + 5)
    p.line(points, shade(color, 0.65), width + 2)
    p.line(points, color, width)
    p.line([(x - 2, y - 2) for x, y in points], shade(color, 1.4), max(2, width * 0.18))


def flange(p: Painter, x: float, y: float, horizontal=True):
    if horizontal:
        p.round((x - 11, y - 5, x + 11, y + 5), 2, (30, 35, 37, 255))
        p.box((x - 9, y - 3, x + 9, y + 3), (103, 115, 116, 255))
        for dx in (-7, 7):
            p.ellipse((x + dx - 1.3, y - 1.3, x + dx + 1.3, y + 1.3), (194, 195, 181, 255))
    else:
        p.round((x - 5, y - 11, x + 5, y + 11), 2, (30, 35, 37, 255))
        p.box((x - 3, y - 9, x + 3, y + 9), (103, 115, 116, 255))


def gear(p: Painter, cx: float, cy: float, radius: float, angle: float, color=(104, 117, 119), teeth=10):
    for i in range(teeth):
        a = angle + i * math.tau / teeth
        x = cx + math.cos(a) * radius
        y = cy + math.sin(a) * radius
        p.round((x - radius * 0.13, y - radius * 0.13, x + radius * 0.13, y + radius * 0.13), 1, shade(color, 0.8))
    p.ellipse((cx - radius * 0.82, cy - radius * 0.82, cx + radius * 0.82, cy + radius * 0.82), (25, 30, 32, 255), shade(color, 0.6), 3)
    p.ellipse((cx - radius * 0.64, cy - radius * 0.64, cx + radius * 0.64, cy + radius * 0.64), color)
    for i in range(5):
        a = angle + i * math.tau / 5
        p.line([(cx + math.cos(a) * radius * 0.18, cy + math.sin(a) * radius * 0.18),
                (cx + math.cos(a) * radius * 0.57, cy + math.sin(a) * radius * 0.57)], (37, 44, 46, 255), radius * 0.15)
    p.ellipse((cx - radius * 0.19, cy - radius * 0.19, cx + radius * 0.19, cy + radius * 0.19), (177, 183, 175, 255), (30, 35, 36, 255), 2)


class FurnaceArt:
    def __init__(self, key: str):
        self.key = key
        self.cfg = TIERS[key]
        self.w = self.cfg["w"]
        self.h = self.cfg["h"]
        self.size = self.cfg["size"]
        self.n = self.cfg["stacks"]
        self.cx = self.w / 2
        self.ground = self.h - (44 if self.n == 1 else 54)
        self.body_w = self.size * 47 + 15
        self.body_h = self.size * 39 + 24
        self.x1 = self.cx - self.body_w / 2
        self.x2 = self.cx + self.body_w / 2
        self.bottom = self.ground - 20
        self.top = self.bottom - self.body_h
        self.centers = [self.cx + (i - (self.n - 1) / 2) * self.body_w / (self.n + 0.55) for i in range(self.n)]
        self.metal = [(83, 96, 100), (76, 94, 103), (78, 83, 83)][self.n - 1]
        self.dark = (43, 51, 54)
        self.light = (137, 151, 151)

    def shadow(self) -> Image.Image:
        p = Painter(self.w, self.h)
        p.ellipse((self.x1 - 10, self.ground - 13, self.x2 + 35, self.ground + 22), (13, 17, 19, 105))
        p.poly([(self.x1 + 12, self.top + 20), (self.x2 + 16, self.top + 38), (self.x2 + 40, self.ground + 8),
                (self.x2 - 4, self.ground + 13), (self.x2 - 8, self.bottom)], (15, 19, 21, 80))
        return p.finish(self.w, self.h)

    def foundation(self, p: Painter):
        p.poly([(self.x1 - 16, self.bottom), (self.x2 + 16, self.bottom), (self.x2 + 25, self.ground),
                (self.x1 - 24, self.ground)], (49, 55, 56, 255), (25, 30, 32, 255), 3)
        p.poly([(self.x1 - 16, self.bottom), (self.x2 + 16, self.bottom), (self.x2 + 11, self.bottom + 13),
                (self.x1 - 18, self.bottom + 13)], (103, 105, 96, 255), (31, 35, 35, 255), 2)
        for i in range(self.size + 1):
            x = self.x1 - 14 + i * (self.body_w + 28) / self.size
            p.line([(x, self.bottom + 14), (x - 3, self.ground - 2)], (29, 34, 35, 255), 2)
        p.line([(self.x1 - 18, self.ground - 10), (self.x2 + 19, self.ground - 10)], (77, 80, 74, 255), 2)
        # Hazard markers on the front lip.
        for i in range(self.size * 2):
            x = self.x1 - 8 + i * (self.body_w + 12) / (self.size * 2)
            p.poly([(x, self.bottom + 3), (x + 12, self.bottom + 3), (x + 7, self.bottom + 11), (x - 5, self.bottom + 11)],
                   (173, 126, 44, 255) if i % 2 == 0 else (42, 46, 45, 255))

    def chimneys(self, p: Painter):
        stack_w = 27 + self.n * 5
        chimney_h = 65 + self.n * 18
        for i, x in enumerate(self.centers):
            top = self.top - chimney_h + (i % 2) * 7
            bottom = self.top + 24
            p.poly([(x - stack_w / 2 - 5, bottom), (x - stack_w / 2 - 2, top), (x + stack_w / 2 + 2, top),
                    (x + stack_w / 2 + 6, bottom)], shade(self.metal, 0.7), (26, 31, 33, 255), 3)
            p.poly([(x + stack_w * 0.18, top + 3), (x + stack_w / 2 + 2, top), (x + stack_w / 2 + 6, bottom),
                    (x + stack_w * 0.18, bottom)], shade(self.metal, 0.48))
            p.line([(x - stack_w * 0.28, top + 9), (x - stack_w * 0.30, bottom - 8)], shade(self.light, 0.75), 3)
            for y in (top + 20, top + 45, bottom - 12):
                flange(p, x, y, False)
            p.ellipse((x - stack_w / 2 - 5, top - 9, x + stack_w / 2 + 5, top + 8), (28, 33, 34, 255), (111, 120, 117, 255), 3)
            p.ellipse((x - stack_w / 2 + 1, top - 5, x + stack_w / 2 - 1, top + 4), (13, 17, 18, 255))
            p.box((x - stack_w / 2 - 8, bottom - 8, x + stack_w / 2 + 8, bottom + 4), (46, 53, 54, 255), (24, 29, 30, 255), 2)

    def pipework(self, p: Painter):
        # Rear manifold and distinct north-connected outlet flanges.
        manifold_y = self.top + 20
        pipe(p, [(self.x1 + 12, manifold_y), (self.x2 - 12, manifold_y)], 11, (72, 87, 91))
        for x in self.centers:
            pipe(p, [(x, manifold_y), (x, self.top - 17)], 10, (81, 96, 98))
            flange(p, x, manifold_y - 3, False)
        side_x = self.x2 - 10
        pipe(p, [(side_x, self.top + 26), (side_x + 19, self.top + 44), (side_x + 19, self.bottom - 30)], 10, (67, 80, 84))
        for y in (self.top + 65, self.bottom - 48):
            flange(p, side_x + 19, y, False)
        # Coal/ore feed hopper on the side.
        hx = self.x1 + 5
        hy = self.top + 42
        p.poly([(hx - 25, hy), (hx + 20, hy), (hx + 12, hy + 35), (hx - 14, hy + 35)], (83, 91, 89, 255), (27, 32, 33, 255), 3)
        p.box((hx - 28, hy - 8, hx + 23, hy + 3), (48, 56, 57, 255), (25, 30, 31, 255), 2)
        p.line([(hx - 17, hy + 5), (hx - 10, hy + 28)], (139, 144, 132, 255), 2)

    def body(self, p: Painter):
        # Main shell, shoulders and vertical reinforcement.
        p.poly([(self.x1 + 12, self.top), (self.x2 - 12, self.top), (self.x2, self.top + 25),
                (self.x2, self.bottom), (self.x1, self.bottom), (self.x1, self.top + 25)],
               shade(self.metal, 0.72), (24, 29, 31, 255), 3)
        panel(p, self.x1 + 9, self.top + 28, self.x2 - 9, self.bottom - 8, self.metal, True)
        p.poly([(self.x1 + 9, self.top + 28), (self.x2 - 9, self.top + 28), (self.x2 - 20, self.top + 46),
                (self.x1 + 20, self.top + 46)], shade(self.metal, 1.22), (32, 38, 40, 255), 2)
        # Refractory brick band around the lower hearth.
        brick_top = self.bottom - self.size * 13 - 20
        p.box((self.x1 + 5, brick_top, self.x2 - 5, self.bottom - 4), (67, 54, 45, 255))
        row_h = 12
        for row, y in enumerate(range(int(brick_top), int(self.bottom - 5), row_h)):
            offset = 0 if row % 2 == 0 else 13
            for x in range(int(self.x1 + 7 - offset), int(self.x2 - 6), 26):
                p.box((x + 1, y + 1, min(x + 24, self.x2 - 7), y + row_h - 1),
                      (104 + (x // 7 % 3) * 6, 75 + (x // 5 % 4) * 4, 56, 255))
        for i in range(self.n + 1):
            x = self.x1 + i * self.body_w / self.n
            p.box((x - 5, self.top + 30, x + 5, self.bottom - 3), (47, 57, 60, 255), (25, 30, 31, 255), 1.5)
            p.line([(x - 2, self.top + 36), (x - 2, self.bottom - 8)], (119, 132, 132, 255), 1.5)
        rivets(p, self.x1 + 18, self.top + 51, self.x2 - 18, self.top + 51, 20)
        rivets(p, self.x1 + 15, self.bottom - 10, self.x2 - 15, self.bottom - 10, 20)
        # Tier identification plates.
        for i in range(self.n):
            x = self.cx + (i - (self.n - 1) / 2) * 20
            p.box((x - 5, self.top + 9, x + 5, self.top + 15), self.cfg["accent"])

    def doors(self, p: Painter):
        door_w = min(61, self.body_w / (self.n + 1) * 0.65)
        door_h = 48 + self.n * 5
        y2 = self.bottom - 24
        y1 = y2 - door_h
        for x in self.centers:
            p.round((x - door_w / 2 - 6, y1 - 6, x + door_w / 2 + 6, y2 + 5), 7, (27, 31, 31, 255), (121, 119, 105, 255), 3)
            p.round((x - door_w / 2, y1, x + door_w / 2, y2), door_w * 0.30, (15, 17, 17, 255), (54, 58, 55, 255), 3)
            p.box((x - door_w * 0.34, y1 + 8, x + door_w * 0.34, y1 + 13), (67, 68, 59, 255))
            for dy in (19, 28):
                p.line([(x - door_w * 0.34, y1 + dy), (x + door_w * 0.34, y1 + dy)], (43, 43, 37, 255), 3)
            flange(p, x, y1 - 6, True)

    def electrical(self, p: Painter):
        # Transformer / control cabinet, cables and fan housings.
        cab_w = 28 + self.n * 3
        x2 = self.x2 + 4
        y1 = self.top + 66
        p.round((x2 - 2, y1, x2 + cab_w, y1 + 63), 3, (42, 51, 55, 255), (22, 28, 30, 255), 3)
        p.box((x2 + 4, y1 + 7, x2 + cab_w - 6, y1 + 28), (25, 34, 37, 255), (91, 111, 115, 255), 1)
        for i in range(4):
            p.line([(x2 + 6, y1 + 36 + i * 5), (x2 + cab_w - 8, y1 + 36 + i * 5)], (103, 113, 111, 255), 2)
        pipe(p, [(x2 + 6, y1 + 62), (x2 + 6, y1 + 77), (self.x2 - 10, y1 + 77)], 5, (34, 39, 39))
        fan_r = 17 + self.n * 2
        fx = self.x1 + 18 + fan_r
        fy = self.top + 77
        p.ellipse((fx - fan_r - 5, fy - fan_r - 5, fx + fan_r + 5, fy + fan_r + 5), (29, 35, 37, 255), (114, 126, 124, 255), 3)
        p.ellipse((fx - fan_r, fy - fan_r, fx + fan_r, fy + fan_r), (18, 24, 26, 255))
        self.fan_center = (fx, fy, fan_r * 0.77)
        # Small roof vents.
        for i in range(self.n + 1):
            vx = self.x1 + 30 + i * (self.body_w - 60) / max(1, self.n)
            vy = self.top + 35
            p.box((vx - 10, vy - 3, vx + 10, vy + 8), (42, 49, 50, 255))
            for k in range(3):
                p.line([(vx - 7, vy + k * 3), (vx + 7, vy + k * 3)], (111, 119, 112, 255), 1)

    def render_base(self) -> Image.Image:
        p = Painter(self.w, self.h)
        self.foundation(p)
        self.chimneys(p)
        self.pipework(p)
        self.body(p)
        self.doors(p)
        self.electrical(p)
        # Deterministic chips and soot, kept subtle at normal zoom.
        rng = random.Random(153 + self.n * 991)
        for _ in range(45 + self.n * 24):
            x = rng.uniform(self.x1 + 12, self.x2 - 12)
            y = rng.uniform(self.top + 48, self.bottom - 15)
            if rng.random() < 0.55:
                p.line([(x, y), (x + rng.uniform(1, 5), y + rng.uniform(-1, 1))], (151, 157, 148, 42), 1)
            else:
                p.ellipse((x, y, x + rng.uniform(1, 4), y + rng.uniform(1, 5)), (15, 19, 19, 40))
        return p.finish(self.w, self.h)

    def render_glow(self, frame: int) -> Image.Image:
        p = Painter(self.w, self.h)
        pulse = 0.78 + 0.16 * math.sin(frame / 8 * math.tau) + 0.06 * math.sin(frame * 2.7)
        door_w = min(48, self.body_w / (self.n + 1) * 0.50)
        y2 = self.bottom - 28
        y1 = y2 - (40 + self.n * 4)
        for x in self.centers:
            # Coal bed and flame tongues.
            for j in range(7):
                cx = x + (j - 3) * door_w * 0.12
                cy = y2 - 8 + math.sin(j * 2.1 + frame) * 2
                r = door_w * (0.08 + 0.025 * math.sin(frame + j))
                p.ellipse((cx - r, cy - r * 0.65, cx + r, cy + r * 0.65),
                          (255, round(112 * pulse + 50), 20, 230))
            for j in range(3):
                fx = x + (j - 1) * door_w * 0.19
                fh = (12 + 7 * math.sin(frame * 0.9 + j * 1.8)) * pulse
                p.poly([(fx - 6, y2 - 9), (fx - 3, y2 - 22 - fh * 0.45), (fx + 1, y2 - 18 - fh),
                        (fx + 6, y2 - 12), (fx + 4, y2 - 8)], (255, 176, 47, 190))
            p.line([(x - door_w * 0.34, y1 + 19), (x + door_w * 0.34, y1 + 19)], (255, 117, 28, 150), 2)
        image = p.finish(self.w, self.h)
        # Ground light is blurred separately and remains inside the canvas.
        light = Image.new("RGBA", image.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(light)
        for x in self.centers:
            r = 48 + self.n * 14
            ld.ellipse((x - r, self.ground - 25, x + r, self.ground + 20), (255, 105, 20, round(48 * pulse)))
        light = light.filter(ImageFilter.GaussianBlur(13 + self.n * 2))
        image.alpha_composite(light)
        return image

    def render_machinery(self, frame: int) -> Image.Image:
        p = Painter(self.w, self.h)
        fx, fy, r = self.fan_center
        gear(p, fx, fy, r, frame * math.tau / 8, (93, 111, 116), teeth=8 + self.n)
        # A second, smaller gearbox wheel on the other side.
        gx = self.x2 + 17 + self.n * 3
        gy = self.top + 91
        gear(p, gx, gy, 10 + self.n, -frame * math.tau / 8, (92, 102, 101), teeth=8)
        # Status lamps scan green/amber in a repeating sequence.
        for i in range(self.n + 1):
            lx = self.x2 + 9 + i * 7
            ly = self.top + 75
            on = (frame // 2 + i) % 4 != 0
            color = (91, 221, 128, 255) if on and i % 2 == 0 else ((238, 168, 54, 255) if on else (42, 56, 50, 255))
            p.ellipse((lx - 2.2, ly - 2.2, lx + 2.2, ly + 2.2), color, (20, 27, 26, 255), 1)
            if on:
                p.ellipse((lx - 1, ly - 1, lx + 0.5, ly + 0.5), (235, 255, 211, 190))
        # Walking beam / piston indicator above each furnace door.
        for i, x in enumerate(self.centers):
            py = self.top + 51 + math.sin((frame + i * 2) * math.tau / 8) * 3
            p.box((x - 12, py, x + 12, py + 5), (126, 137, 133, 255), (30, 36, 36, 255), 1)
            p.line([(x, py + 5), (x, py + 17)], (174, 180, 169, 255), 3)
        return p.finish(self.w, self.h)

    def render_smoke(self, frame: int) -> Image.Image:
        p = Painter(self.w, self.h)
        stack_w = 27 + self.n * 5
        chimney_h = 65 + self.n * 18
        for i, x in enumerate(self.centers):
            top = self.top - chimney_h + (i % 2) * 7
            for j in range(4):
                phase = ((frame / 16 + j / 4 + i * 0.17) % 1.0)
                y = top - 8 - phase * (55 + self.n * 12)
                xx = x + math.sin(phase * 5 + i) * (5 + phase * 15)
                r = (8 + phase * (15 + self.n * 3)) * (0.8 + j * 0.12)
                alpha = int((1 - phase) * (38 + self.n * 5))
                p.ellipse((xx - r, y - r * 0.7, xx + r, y + r * 0.7), (175, 177, 168, alpha))
        image = p.finish(self.w, self.h)
        return image.filter(ImageFilter.GaussianBlur(2.2))

    def render_remnants(self) -> Image.Image:
        p = Painter(self.w, self.h)
        # Broken foundation, fallen stack and scattered plate.
        p.poly([(self.x1 - 20, self.ground - 15), (self.x2 + 20, self.ground - 15), (self.x2 + 12, self.ground + 8),
                (self.x1 - 12, self.ground + 8)], (53, 57, 55, 255), (25, 29, 29, 255), 3)
        rng = random.Random(900 + self.n)
        for i in range(13 + self.n * 6):
            x = rng.uniform(self.x1 - 10, self.x2 - 10)
            y = rng.uniform(self.ground - 38, self.ground - 8)
            w = rng.uniform(8, 27)
            h = rng.uniform(4, 14)
            p.poly([(x, y), (x + w, y - h * 0.4), (x + w * 0.8, y + h), (x + 3, y + h * 0.7)],
                    shade(self.metal, rng.uniform(0.45, 0.9)), (26, 30, 30, 255), 1.5)
        sx = self.x1 + self.body_w * 0.35
        sy = self.ground - 30
        p.line([(sx - 30, sy - 5), (sx + 45, sy - 34)], (25, 30, 31, 255), 30 + self.n * 4)
        p.line([(sx - 30, sy - 5), (sx + 45, sy - 34)], shade(self.metal, 0.65), 23 + self.n * 4)
        for t in (0.1, 0.5, 0.85):
            x = sx - 30 + 75 * t
            y = sy - 5 - 29 * t
            p.line([(x - 4, y - 11), (x + 5, y + 10)], (37, 43, 44, 255), 4)
        return p.finish(self.w, self.h)

    def save(self):
        base = self.render_base()
        base.save(ENTITY / f"furnace-{self.key}-base.png")
        self.shadow().save(ENTITY / f"furnace-{self.key}-shadow.png")
        self.render_remnants().save(ENTITY / f"furnace-{self.key}-remnants.png")
        save_sheet([self.render_glow(i) for i in range(8)], ENTITY / f"furnace-{self.key}-glow.png", 4)
        save_sheet([self.render_machinery(i) for i in range(8)], ENTITY / f"furnace-{self.key}-machinery.png", 4)
        save_sheet([self.render_smoke(i) for i in range(16)], ENTITY / f"furnace-{self.key}-smoke.png", 4)


def save_sheet(frames: list[Image.Image], path: Path, columns: int):
    w, h = frames[0].size
    rows = math.ceil(len(frames) / columns)
    sheet = Image.new("RGBA", (w * columns, h * rows), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        sheet.paste(frame, ((i % columns) * w, (i // columns) * h), frame)
    sheet.save(path, optimize=True)


def draw_icon_furnace(size: int, stacks: int, accent: Color, technology=False) -> Image.Image:
    scale = 4
    p = Painter(size, size, scale)
    if technology:
        # Gear-like outer ring and dark blue technology medallion.
        cx = cy = size / 2
        r = size * 0.43
        for i in range(16):
            a = i * math.tau / 16
            x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
            p.round((x - 9, y - 9, x + 9, y + 9), 2, (83, 104, 113, 255))
        p.ellipse((size * 0.07, size * 0.07, size * 0.93, size * 0.93), (32, 48, 58, 255), (123, 145, 151, 255), 5)
        p.ellipse((size * 0.12, size * 0.12, size * 0.88, size * 0.88), (42, 62, 71, 255), (19, 30, 37, 255), 4)
    # Coordinate system based on 128 centre, then scale to requested size.
    q = Painter(128, 128, 1) if size == 128 else None
    # Draw in normalized coordinates directly.
    def X(v): return v * size / 128
    def box(xy, fill, outline=None, width=1):
        p.box(tuple(X(v) for v in xy), fill, outline, X(width))
    def poly(points, fill, outline=None, width=1):
        p.poly([(X(x), X(y)) for x, y in points], fill, outline, X(width))
    def ellipse(xy, fill, outline=None, width=1):
        p.ellipse(tuple(X(v) for v in xy), fill, outline, X(width))
    centers = [64] if stacks == 1 else ([47, 81] if stacks == 2 else [38, 64, 90])
    sw = 17 if stacks == 1 else 14
    for x in centers:
        top = 22 if stacks == 1 else 28 + (x == 64 and stacks == 3) * -5
        poly([(x - sw / 2, 62), (x - sw / 2 + 2, top), (x + sw / 2 - 2, top), (x + sw / 2, 62)],
             (77, 94, 99, 255), (23, 31, 34, 255), 3)
        ellipse((x - sw / 2 - 2, top - 5, x + sw / 2 + 2, top + 4), (20, 27, 29, 255), (139, 151, 149, 255), 2)
        box((x - sw / 2 - 2, top + 12, x + sw / 2 + 2, top + 16), (111, 123, 122, 255))
    poly([(28, 57), (100, 57), (108, 105), (20, 105)], (69, 83, 87, 255), (22, 29, 31, 255), 3)
    box((25, 100, 103, 112), (46, 54, 55, 255), (22, 27, 28, 255), 3)
    for i in range(stacks + 1):
        x = 27 + i * 74 / stacks
        box((x - 2, 60, x + 2, 103), (111, 124, 124, 255))
    for x in centers:
        dw = 24 if stacks < 3 else 19
        ellipse((x - dw / 2 - 2, 74, x + dw / 2 + 2, 101), (18, 22, 22, 255), (130, 125, 107, 255), 2)
        poly([(x - dw * 0.32, 96), (x - dw * 0.15, 84), (x, 90), (x + dw * 0.2, 80), (x + dw * 0.34, 96)],
             (*accent[:3], 245))
        box((x - dw * 0.35, 96, x + dw * 0.35, 99), (255, 202, 83, 255))
    for i in range(stacks):
        x = 38 + i * (52 / max(1, stacks - 1)) if stacks > 1 else 64
        box((x - 3, 63, x + 3, 67), accent)
    # Small circuit accent.
    box((91, 66, 103, 78), (29, 40, 43, 255), (111, 139, 145, 255), 1)
    box((94, 69, 100, 75), (91, 204, 151, 255))
    image = p.finish(size, size)
    return image


def draw_recipe(molten: bool) -> Image.Image:
    size = 128
    p = Painter(size, size, 4)
    # Coal and ore at upper-left.
    for x, y, r, color in [(28, 31, 14, (43, 48, 49)), (46, 23, 10, (57, 61, 60)), (23, 50, 9, (31, 35, 36))]:
        p.poly([(x - r, y), (x - r * 0.4, y - r * 0.8), (x + r * 0.7, y - r * 0.5), (x + r, y + r * 0.4),
                (x + r * 0.2, y + r), (x - r * 0.7, y + r * 0.7)], color, (18, 23, 24, 255), 2)
        p.line([(x - r * 0.3, y - r * 0.4), (x + r * 0.3, y - r * 0.1)], (112, 116, 108, 100), 2)
    for i, (x, y) in enumerate([(76, 28), (94, 39), (75, 46)]):
        p.poly([(x - 11, y - 4), (x - 3, y - 11), (x + 9, y - 6), (x + 11, y + 5), (x, y + 11), (x - 10, y + 6)],
               (139, 103, 72, 255), (48, 39, 33, 255), 2)
        p.poly([(x - 5, y - 5), (x + 1, y - 8), (x + 5, y - 2), (x - 1, y + 1)], (183, 144, 101, 255))
    if not molten:
        # Stacked iron plates.
        for y in (91, 80, 69):
            p.poly([(26, y), (73, y - 13), (105, y + 1), (57, y + 16)], (111, 132, 139, 255), (29, 39, 43, 255), 2)
            p.poly([(26, y), (57, y + 16), (57, y + 22), (26, y + 6)], (61, 79, 86, 255), (29, 39, 43, 255), 1.5)
            p.poly([(57, y + 16), (105, y + 1), (105, y + 7), (57, y + 22)], (79, 99, 106, 255), (29, 39, 43, 255), 1.5)
            p.line([(36, y), (72, y - 9), (94, y)], (179, 194, 194, 160), 2)
    else:
        # Glowing blue-white molten iron stream and crucible.
        p.poly([(31, 66), (96, 66), (87, 105), (41, 105)], (63, 77, 82, 255), (24, 32, 35, 255), 3)
        p.ellipse((28, 58, 99, 76), (22, 31, 36, 255), (122, 139, 143, 255), 3)
        p.ellipse((36, 62, 91, 72), (24, 104, 157, 255))
        p.arc((40, 61, 88, 73), 10, 170, (126, 231, 255, 255), 3)
        p.poly([(72, 65), (83, 65), (76, 86), (70, 86)], (61, 183, 235, 240))
        p.poly([(73, 66), (77, 66), (74, 82), (71, 82)], (184, 244, 255, 230))
        p.ellipse((65, 94, 82, 108), (38, 151, 214, 220))
    return p.finish(128, 128)


def main():
    metrics = {}
    for key, cfg in TIERS.items():
        FurnaceArt(key).save()
        metrics[key] = {
            "width": cfg["w"],
            "height": cfg["h"],
            "shift": [0.0, cfg["shift_y"] / 32],
        }
        draw_icon_furnace(128, cfg["stacks"], cfg["accent"]).save(ICONS / f"furnace-{key}.png")
    for i, key in enumerate(TIERS, start=1):
        cfg = TIERS[key]
        draw_icon_furnace(256, cfg["stacks"], cfg["accent"], technology=True).save(TECH / f"blast-furnace-{i}.png")
    draw_recipe(False).save(ICONS / "recipe-iron-plates.png")
    draw_recipe(True).save(ICONS / "recipe-molten-iron.png")

    lines = ["-- Generated by tools/generate_graphics.py. Pixel dimensions refer to source PNGs.", "return {"]
    for key, data in metrics.items():
        lines.append(f'  {key} = {{width = {data["width"]}, height = {data["height"]}, shift = {{{data["shift"][0]}, {data["shift"][1]}}}}},')
    lines.append("}")
    (ROOT / "prototypes" / "sprite-metrics.lua").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
