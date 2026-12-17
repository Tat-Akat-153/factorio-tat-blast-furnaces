#!/usr/bin/env python3
"""Generate every custom image used by Tat's Blast Furnaces.

The artwork is original procedural raster art: no Wube sprite is loaded,
traced, recoloured or shipped.  The renderer deliberately works at 64 source
pixels per tile and the prototypes draw the resulting sheets at scale 0.5.

Usage: python3 tools/generate_graphics.py
Requirements: Pillow and NumPy.
"""
from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
ENTITY = ROOT / "graphics" / "entity"
ICONS = ROOT / "graphics" / "icons"
TECH = ROOT / "graphics" / "technology"
for directory in (ENTITY, ICONS, TECH):
    directory.mkdir(parents=True, exist_ok=True)

SS = 2
TAU = math.tau
Point = tuple[float, float]
Color = tuple[int, int, int] | tuple[int, int, int, int]

# ground is the centre of the tile diamond in source pixels.  sprite-metrics
# derives shift from this exact point, so art and collision stay aligned.
TIERS = {
    "small": {
        "index": 1, "n": 3, "w": 384, "h": 448, "cx": 188, "ground": 356,
        "base_w": 192, "units": 1, "unit_w": 130, "spacing": 0,
        "body_h": 98, "shaft_h": 112, "depth": 24, "stoves": 1, "fans": 1,
        "metal": (57, 83, 78), "metal2": (83, 105, 101),
        "accent": (218, 157, 54), "extension": 4.8,
    },
    "medium": {
        "index": 2, "n": 5, "w": 576, "h": 640, "cx": 282, "ground": 510,
        "base_w": 320, "units": 2, "unit_w": 120, "spacing": 136,
        "body_h": 114, "shaft_h": 132, "depth": 30, "stoves": 1, "fans": 2,
        "metal": (53, 76, 79), "metal2": (88, 108, 111),
        "accent": (230, 168, 58), "extension": 6.2,
    },
    "large": {
        "index": 3, "n": 7, "w": 768, "h": 832, "cx": 374, "ground": 660,
        "base_w": 448, "units": 3, "unit_w": 116, "spacing": 128,
        "body_h": 130, "shaft_h": 148, "depth": 36, "stoves": 2, "fans": 3,
        "metal": (55, 68, 68), "metal2": (91, 105, 104),
        "accent": (241, 177, 61), "extension": 7.6,
    },
}

INK = (18, 24, 25, 255)
BLACK = (13, 18, 19, 255)
DARK = (31, 39, 40, 255)
STEEL = (126, 143, 143)
SILVER = (166, 184, 184)
RUST = (133, 78, 38)
BRICK = (116, 67, 42)


def rgba(color: Color, alpha: int | None = None) -> tuple[int, int, int, int]:
    a = color[3] if alpha is None and len(color) > 3 else (alpha if alpha is not None else 255)
    return (*color[:3], max(0, min(255, a)))


def shade(color: Color, factor: float, alpha: int | None = None) -> Color:
    rgb = tuple(max(0, min(255, round(c * factor))) for c in color[:3])
    a = color[3] if alpha is None and len(color) > 3 else (alpha if alpha is not None else 255)
    return (*rgb, a)


def mix(a: Color, b: Color, t: float) -> Color:
    return tuple(round(x * (1 - t) + y * t) for x, y in zip(a[:3], b[:3])) + (255,)


class Canvas:
    def __init__(self, w: int, h: int, ss: int = SS):
        self.w, self.h, self.ss = w, h, ss
        self.image = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
        self.draw = ImageDraw.Draw(self.image)

    def xy(self, xy: Sequence[float]):
        return tuple(round(v * self.ss) for v in xy)

    def width(self, width: float):
        return max(1, round(width * self.ss))

    def rect(self, xy, fill, outline=None, width=1, radius=0):
        box = self.xy(xy)
        if radius:
            self.draw.rounded_rectangle(box, radius=round(radius * self.ss), fill=fill,
                                        outline=outline, width=self.width(width))
        else:
            self.draw.rectangle(box, fill=fill, outline=outline, width=self.width(width))

    def poly(self, points: Iterable[Point], fill: Color, outline: Color | None = None, width=1.7):
        pts = [self.xy(p) for p in points]
        self.draw.polygon(pts, fill=fill)
        if outline:
            self.draw.line(pts + [pts[0]], fill=outline, width=self.width(width), joint="curve")

    def gradient(self, points: Sequence[Point], top: Color, bottom: Color,
                 outline: Color | None = None, width=1.7, horizontal=False):
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)
        mask = Image.new("L", self.image.size, 0)
        ImageDraw.Draw(mask).polygon([self.xy(p) for p in points], fill=255)
        grad = Image.new("RGBA", self.image.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(grad)
        length = max(1, int((x2 - x1) if horizontal else (y2 - y1)) + 1)
        for i in range(length):
            color = mix(top, bottom, i / max(1, length - 1))
            if horizontal:
                x = x1 + i
                gd.line([self.xy((x, y1)), self.xy((x + 1.5, y2))], fill=color,
                        width=self.ss * 2)
            else:
                y = y1 + i
                gd.line([self.xy((x1, y)), self.xy((x2, y))], fill=color,
                        width=self.ss * 2)
        self.image = Image.composite(grad, self.image, mask)
        self.draw = ImageDraw.Draw(self.image)
        if outline:
            pts = [self.xy(p) for p in points]
            self.draw.line(pts + [pts[0]], fill=outline, width=self.width(width), joint="curve")

    def line(self, points: Sequence[Point], fill: Color, width=1.0):
        pts = [self.xy(p) for p in points]
        self.draw.line(pts, fill=fill, width=self.width(width), joint="curve")
        if len(points) > 2:
            r = width / 2
            for x, y in points[1:-1]:
                self.ellipse((x - r, y - r, x + r, y + r), fill)

    def ellipse(self, xy, fill, outline=None, width=1):
        self.draw.ellipse(self.xy(xy), fill=fill, outline=outline, width=self.width(width))

    def arc(self, xy, start, end, fill, width=1):
        self.draw.arc(self.xy(xy), start, end, fill=fill, width=self.width(width))

    def finish(self) -> Image.Image:
        return self.image.resize((self.w, self.h), Image.Resampling.LANCZOS)


def bolt(c: Canvas, x, y, r=1.8, light=SILVER):
    c.ellipse((x - r, y - r, x + r, y + r), INK)
    c.ellipse((x - r * .65, y - r * .70, x + r * .45, y + r * .35), shade(light, .82))
    c.line([(x - r * .36, y), (x + r * .34, y)], shade(light, .35), .65)


def bolt_row(c: Canvas, x1, x2, y, step=14, r=1.5):
    x = x1
    while x <= x2 + .1:
        bolt(c, x, y, r)
        x += step


def pipe(c: Canvas, points: Sequence[Point], width=11, color=STEEL, joints=True):
    c.line(points, INK, width + 4)
    c.line(points, shade(color, .38), width + 1.4)
    c.line(points, color, width)
    c.line([(x - width * .12, y - width * .18) for x, y in points],
           shade(color, 1.48, 210), max(1.2, width * .15))
    c.line([(x + width * .20, y + width * .19) for x, y in points],
           shade(color, .55, 180), max(1, width * .10))
    if joints:
        for x, y in points[1:-1]:
            c.ellipse((x - width * .58, y - width * .58, x + width * .58, y + width * .58),
                      shade(color, .64), INK, 1.4)
            c.arc((x - width * .43, y - width * .43, x + width * .43, y + width * .43),
                  190, 330, shade(color, 1.42), max(1, width * .12))


def flange(c: Canvas, x, y, horizontal=True, size=11, color=STEEL):
    if horizontal:
        c.rect((x - size, y - 4.5, x + size, y + 4.5), shade(color, .55), INK, 1.3, 2)
        c.rect((x - size + 2, y - 2.4, x + size - 2, y + 2.4), color)
        for dx in (-size * .65, size * .65):
            bolt(c, x + dx, y, 1.35)
    else:
        c.rect((x - 4.5, y - size, x + 4.5, y + size), shade(color, .55), INK, 1.3, 2)
        c.rect((x - 2.4, y - size + 2, x + 2.4, y + size - 2), color)
        for dy in (-size * .65, size * .65):
            bolt(c, x, y + dy, 1.35)


class FurnaceArt:
    def __init__(self, key: str):
        self.key = key
        self.cfg = TIERS[key]
        self.n = self.cfg["n"]
        self.w, self.h = self.cfg["w"], self.cfg["h"]
        self.cx, self.ground = self.cfg["cx"], self.cfg["ground"]
        self.metal = self.cfg["metal"]
        self.metal2 = self.cfg["metal2"]
        self.half_base = self.cfg["base_w"] / 2
        self.base_h = self.half_base * .48
        self.bottom = self.ground + self.base_h * .20
        self.units: list[dict] = []
        self.fans: list[tuple[float, float, float]] = []
        self.stacks: list[dict] = []
        self.lamps: list[Point] = []
        self.cabinet_anchor: Point = (self.cx, self.ground - 80)
        self._layout()

    def _layout(self):
        count = self.cfg["units"]
        spacing = self.cfg["spacing"]
        uw = self.cfg["unit_w"]
        for i in range(count):
            x = self.cx + (i - (count - 1) / 2) * spacing
            bh = self.cfg["body_h"] * (1.05 if self.key == "large" and i == 1 else 1)
            sh = self.cfg["shaft_h"] * (1.06 if self.key == "large" and i == 1 else 1)
            body_top = self.bottom - bh
            top = body_top - sh
            self.units.append({
                "x": x, "uw": uw, "bh": bh, "sh": sh, "body_top": body_top,
                "top": top, "left": x - uw / 2, "right": x + uw / 2,
            })
        left = min(u["left"] for u in self.units)
        right = max(u["right"] for u in self.units)
        self.body_left, self.body_right = left, right
        # Fans sit on the visible left side, clear of the firing doors.
        if self.key == "small":
            self.fans.append((left - 25, self.bottom - 76, 23))
        elif self.key == "medium":
            self.fans.extend([(left - 25, self.bottom - 87, 22),
                               (left + 9, self.bottom - self.cfg["body_h"] - 27, 17)])
        else:
            self.fans.extend([(left - 27, self.bottom - 96, 22),
                              (left - 25, self.bottom - 151, 18),
                              (self.cx - 8, self.bottom - self.cfg["body_h"] - 25, 17)])
        # One or two secondary blast stoves break up the skyline.
        for i in range(self.cfg["stoves"]):
            sx = right + 27 + i * 34
            top = self.bottom - self.cfg["body_h"] * .72 - self.cfg["shaft_h"] * .63 - i * 12
            self.stacks.append({"x": sx, "top": top, "w": 35 + self.n, "index": i})
        self.cabinet_rect = self._cabinet_rect()

    def _cabinet_rect(self):
        cw = 29 + self.n
        y2 = self.ground + self.base_h * .30
        y1 = y2 - 61 - self.n * 2
        x1 = self.cx + self.half_base * .47
        x1 = min(x1, self.body_right + 10)
        if self.cfg["units"] > 1:
            x1 = self.body_right + self.cfg["depth"] + 5
        return x1, y1, x1 + cw, y2

    # --------------------------------------------------------------- foundation
    def shadow(self) -> Image.Image:
        image = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(image)
        cx, gy, hw, hh = self.cx, self.ground, self.half_base, self.base_h
        d.polygon([(cx - hw + 8, gy + 2), (cx + hw + 28, gy + 2),
                   (cx + hw * .63 + 45, gy + hh + 30),
                   (cx - hw * .65 + 20, gy + hh + 25)], fill=(8, 13, 15, 100))
        d.ellipse((cx - hw * .83, gy - hh * .4, cx + hw * .88, gy + hh * 1.35),
                  fill=(8, 13, 15, 100))
        return image.filter(ImageFilter.GaussianBlur(6))

    def foundation(self, c: Canvas, front: bool):
        cx, gy, hw, hh = self.cx, self.ground, self.half_base, self.base_h
        top = [(cx, gy - hh), (cx + hw, gy), (cx, gy + hh), (cx - hw, gy)]
        thick = 11 + self.n
        if not front:
            c.poly(top, (61, 72, 71), INK, 2.6)
            # Large deck plates follow the two isometric axes.
            for i in range(1, 7):
                t = i / 7
                c.line([(cx - hw + hw * t, gy - hh * t),
                        (cx + hw * t, gy + hh * t)], (38, 48, 48, 180), 1.2)
                c.line([(cx + hw - hw * t, gy - hh * t),
                        (cx - hw * t, gy + hh * t)], (82, 94, 90, 110), 1)
            c.line([(cx - hw + 12, gy - 1), (cx, gy + hh - 9),
                    (cx + hw - 12, gy - 1)], (111, 121, 112, 150), 1.6)
            return
        # Two visible vertical rim faces.
        c.poly([(cx - hw, gy), (cx, gy + hh), (cx, gy + hh + thick),
                (cx - hw, gy + thick)], (40, 48, 48), INK, 2)
        c.poly([(cx, gy + hh), (cx + hw, gy), (cx + hw, gy + thick),
                (cx, gy + hh + thick)], (29, 37, 38), INK, 2)
        # Hazard blocks are geometrically interpolated along both front edges.
        for side in (-1, 1):
            start = Point((cx - hw, gy)) if side < 0 else (cx, gy + hh)
            end = Point((cx, gy + hh)) if side < 0 else (cx + hw, gy)
            count = self.n * 4
            for i in range(count):
                if i % 2:
                    continue
                t1, t2 = (i + .12) / count, min(1, (i + .78) / count)
                p1 = (start[0] + (end[0] - start[0]) * t1,
                      start[1] + (end[1] - start[1]) * t1 + 2)
                p2 = (start[0] + (end[0] - start[0]) * t2,
                      start[1] + (end[1] - start[1]) * t2 + 2)
                c.poly([p1, p2, (p2[0], p2[1] + thick - 4), (p1[0], p1[1] + thick - 4)],
                       self.cfg["accent"], None)
        c.line([(cx - hw + 3, gy - 2), (cx, gy + hh - 3), (cx + hw - 3, gy - 2)],
               (132, 143, 134), 2)
        for i in range(1, self.n * 4):
            t = i / (self.n * 4)
            for sign in (-1, 1):
                x = cx + sign * hw * t
                y = gy + hh * (1 - t)
                bolt(c, x, y + 4, 1.35, (139, 148, 137))

    # --------------------------------------------------------------- structures
    def stove(self, c: Canvas, stack: dict):
        x, top, w = stack["x"], stack["top"], stack["w"]
        bottom = self.bottom - 8
        left, right = x - w / 2, x + w / 2
        d = 12
        c.poly([(right, top + 10), (right + d, top + 2), (right + d, bottom - 5),
                (right, bottom)], shade(self.metal, .39), INK, 2)
        c.gradient([(left, top + 10), (right, top + 10), (right, bottom), (left, bottom)],
                   shade(self.metal2, .82), shade(self.metal, .43), INK, 2)
        c.ellipse((left, top - 3, right, top + 20), shade(self.metal2, .95), INK, 2)
        c.ellipse((left + 5, top + 1, right - 5, top + 14), DARK, shade(STEEL, .8), 1.4)
        c.arc((left + 3, top - 1, right - 3, top + 16), 190, 335, SILVER, 1.7)
        for f in (.20, .50, .79):
            y = top + (bottom - top) * f
            c.rect((left - 3, y - 4, right + 3, y + 4), shade(self.metal, .53), INK, 1.2, 1)
            c.line([(left + 3, y - 2), (right - 3, y - 2)], shade(self.metal2, 1.38), 1.4)
            bolt_row(c, left + 7, right - 7, y + 2, 13, 1.25)
        c.line([(left + w * .20, top + 25), (left + w * .20, bottom - 13)],
               shade(self.metal2, 1.28, 150), 2)
        # Inspection hatch and a hot blast main returning to the hearth.
        hy = top + (bottom - top) * .57
        c.rect((left + 6, hy, right - 6, hy + 24), DARK, STEEL, 1.6, 4)
        c.rect((left + 11, hy + 5, right - 11, hy + 18), (44, 51, 48), INK, 1, 2)
        bolt(c, right - 10, hy + 12, 1.5)
        pipe(c, [(x - w * .3, top + 4), (x - w * .3, top - 18),
                 (x - w * .75, top - 28)], max(8, w * .22), shade(STEEL, .88))

    def furnace_unit(self, c: Canvas, u: dict, index: int):
        x, uw = u["x"], u["uw"]
        left, right = u["left"], u["right"]
        bt, bottom = u["body_top"], self.bottom
        d = self.cfg["depth"]
        # Right side of the rectangular hearth.
        c.gradient([(right, bt), (right + d, bt - d * .45), (right + d, bottom - d * .45),
                    (right, bottom)], shade(self.metal2, .76), shade(self.metal, .46), INK, 2.2,
                   horizontal=True)
        for yy in (bt + 20, bt + 52, bottom - 17):
            c.line([(right + 3, yy - d * .10), (right + d - 3, yy - d * .52)],
                   shade(self.metal2, .85, 150), 1.4)
        # Main front shell.
        c.gradient([(left, bt), (right, bt), (right, bottom), (left, bottom)],
                   shade(self.metal2, 1.12), shade(self.metal, .62), INK, 2.3,
                   horizontal=True)
        c.rect((left + 4, bt + 4, right - 4, bt + 28), shade(self.metal, .73), None)
        c.line([(left + 5, bt + 5), (right - 5, bt + 5)], shade(self.metal2, 1.40), 2)
        # Upper ventilation cassette and individual louvres.
        vx1, vx2 = left + uw * .19, right - uw * .19
        vy = bt + 9
        c.rect((vx1, vy, vx2, vy + 17), (19, 27, 28), shade(STEEL, .67), 1.4, 2)
        for j in range(3):
            yy = vy + 4 + j * 4.4
            c.line([(vx1 + 4, yy), (vx2 - 4, yy)], (104, 122, 120), 1.8)
        # Refractory brick strips flank the big firing door.
        door_w = uw * .54
        door_x1, door_x2 = x - door_w / 2, x + door_w / 2
        for side in (-1, 1):
            bx1 = left + 6 if side < 0 else door_x2 + 9
            bx2 = door_x1 - 9 if side < 0 else right - 6
            if bx2 - bx1 < 8:
                continue
            rows = max(3, int((bottom - bt - 37) / 12))
            for row in range(rows):
                yy = bt + 34 + row * 11
                offset = 5 if row % 2 else 0
                for col in range(2):
                    xx = bx1 + col * max(8, (bx2 - bx1) / 2) - offset
                    bw = min(max(7, (bx2 - bx1) / 2 - 2), bx2 - xx)
                    if bw < 4 or xx < bx1 - 2 or xx + bw > bx2 + 2:
                        continue
                    tone = ((row + col + index) % 4) * 7
                    c.rect((xx, yy, xx + bw, yy + 8),
                           (round(105 + tone), round(61 + tone * .45), round(39 + tone * .25)),
                           (57, 38, 29), .8)
                    c.line([(xx + 1, yy + 1), (xx + bw - 1, yy + 1)], (151, 94, 57, 140), .8)
        # Tapered bosh and tall stack, with a visible side plane.
        sh = u["sh"]
        shoulder = bt - sh * .47
        top = u["top"]
        ytop = top + 13
        p_front = [(left + 3, bt + 2), (right - 3, bt + 2),
                   (x + uw * .34, shoulder), (x + uw * .27, ytop),
                   (x - uw * .27, ytop), (x - uw * .34, shoulder)]
        p_side = [(right - 3, bt + 2), (right + d, bt - d * .45),
                  (x + uw * .34 + d * .72, shoulder - d * .38),
                  (x + uw * .27 + d * .55, ytop - d * .30),
                  (x + uw * .27, ytop), (x + uw * .34, shoulder)]
        c.gradient(p_side, shade(self.metal2, .74), shade(self.metal, .42), INK, 2,
                   horizontal=True)
        c.gradient(p_front, shade(self.metal2, 1.10), shade(self.metal, .64), INK, 2.2,
                   horizontal=True)
        # Vertical rolled plates and seams.
        for f in (-.22, .0, .22):
            c.line([(x + uw * f, bt - 4), (x + uw * f * .69, ytop + 8)],
                   shade(self.metal2, 1.22 if f < 0 else .66, 150), max(1.2, uw * .017))
        for fraction in (.08, .39, .72, .94):
            yy = bt - (bt - ytop) * fraction
            half = uw * (.49 - .22 * fraction)
            c.poly([(x - half, yy), (x + half, yy), (x + half - 2, yy + 7),
                    (x - half + 2, yy + 7)], shade(self.metal, .43), INK, 1.3)
            c.line([(x - half + 4, yy + 1), (x + half - 4, yy + 1)],
                   shade(self.metal2, 1.40), 1.5)
            if fraction != .72:
                bolt_row(c, x - half + 8, x + half - 7, yy + 4, 15, 1.25)
        # Charging mouth: thick elliptical lip, dark opening and rim segments.
        rw = uw * .31
        c.ellipse((x - rw - 4, top - 1, x + rw + 4, top + 20), shade(self.metal, .66), INK, 2.2)
        c.ellipse((x - rw, top + 2, x + rw, top + 15), BLACK, shade(SILVER, .82), 1.8)
        c.arc((x - rw + 2, top + 1, x + rw - 2, top + 14), 188, 342, SILVER, 1.8)
        for a in range(0, 360, 60):
            rad = math.radians(a)
            bolt(c, x + math.cos(rad) * (rw + 1), top + 9 + math.sin(rad) * 7, 1.2)
        # Hearth door is layered like a heavy cast casting, not a black hole.
        dh = min(66 + self.n * 3, bottom - bt - 37)
        dy2 = bottom - 13
        dy1 = dy2 - dh
        frame = 7
        c.rect((door_x1 - frame, dy1 - frame, door_x2 + frame, dy2 + frame),
               shade(self.metal, .56), INK, 2.3, 8)
        c.rect((door_x1 - 4, dy1 - 4, door_x2 + 4, dy2 + 4),
               (103, 111, 103), (34, 39, 38), 1.6, 6)
        c.rect((door_x1, dy1, door_x2, dy2), (15, 19, 19), INK, 1.8, 6)
        # Faint fuel bed remains visible even when the animation is faded out.
        c.ellipse((door_x1 + 5, dy2 - 13, door_x2 - 5, dy2 - 2), (83, 32, 13, 180))
        for j in range(4):
            xx = door_x1 + 8 + j * (door_w - 16) / 3
            c.line([(xx, dy1 + 12), (xx, dy2 - 6)], (48, 48, 41), 2.4)
        c.line([(door_x1 + 5, dy1 + 9), (door_x2 - 5, dy1 + 9)], (67, 66, 54), 2)
        for bx in (door_x1 - 5, door_x2 + 5):
            for yy in (dy1 + 4, (dy1 + dy2) / 2, dy2 - 3):
                bolt(c, bx, yy, 1.7)
        u["door"] = (x, dy1 + 4, dy2 - 3, door_w - 8)
        # Feed chute and mechanical ram above the door.
        hx = left - 8
        hy = bt + 2
        c.poly([(hx - 22, hy - 9), (hx + 12, hy - 9), (hx + 8, hy + 20),
                (hx - 15, hy + 20)], shade(self.metal2, .64), INK, 1.8)
        c.rect((hx - 25, hy - 13, hx + 15, hy - 5), shade(self.metal2, .91), INK, 1.7)
        c.line([(hx - 16, hy - 4), (hx - 11, hy + 14)], shade(self.metal2, 1.35), 1.8)
        # Small painted tier marks on the upper stack band.
        for k in range(index + 1):
            c.rect((x - 8 + k * 7, bt - 21, x - 4 + k * 7, bt - 16),
                   self.cfg["accent"], None, 1, 1)
        # Ladder and cage on larger furnaces.
        if self.n >= 5:
            lx = right - 5
            y1, y2 = bt - sh * .63, bt + 2
            c.line([(lx - 4, y1), (lx - 4, y2)], (31, 38, 38), 2)
            c.line([(lx + 4, y1), (lx + 4, y2)], (31, 38, 38), 2)
            for yy in np.arange(y1 + 3, y2, 8):
                c.line([(lx - 5, float(yy)), (lx + 5, float(yy))], STEEL, 1.2)
        lamp = (right - 10, bt + 19)
        u["lamp"] = lamp
        self.lamps.append(lamp)

    def fan_housing(self, c: Canvas, x, y, r):
        pipe(c, [(x - r - 17, y + 4), (x - r - 3, y + 4)], max(8, r * .43), shade(STEEL, .76))
        c.ellipse((x - r - 5, y - r - 5, x + r + 5, y + r + 5), INK)
        c.ellipse((x - r - 3, y - r - 3, x + r + 3, y + r + 3),
                  shade(self.metal2, .77), SILVER, 1.7)
        c.ellipse((x - r, y - r, x + r, y + r), (15, 21, 22), shade(STEEL, .57), 2)
        c.arc((x - r + 2, y - r + 2, x + r - 2, y + r - 2), 190, 330,
              shade(SILVER, .95), 1.6)
        for a in (0, TAU / 3, TAU * 2 / 3):
            bolt(c, x + math.cos(a) * (r + 1), y + math.sin(a) * (r + 1), 1.5)

    def cabinet(self, c: Canvas):
        x1, y1, x2, y2 = self.cabinet_rect
        cw = x2 - x1
        d = 9
        c.poly([(x2, y1), (x2 + d, y1 - 7), (x2 + d, y2 - 7), (x2, y2)],
               shade(self.metal, .38), INK, 1.8)
        c.rect((x1, y1, x2, y2), shade(self.metal, .67), INK, 2, 3)
        c.rect((x1 + 4, y1 + 6, x2 - 4, y1 + 25), (17, 28, 29), STEEL, 1.2, 2)
        c.rect((x1 + 8, y1 + 10, x2 - 8, y1 + 20), (28, 58, 52), None, 1, 1)
        for i in range(4):
            yy = y1 + 34 + i * 5.5
            c.line([(x1 + 7, yy), (x2 - 7, yy)], (100, 115, 111), 1.6)
        pipe(c, [(x1 + 6, y2), (x1 + 6, y2 + 10), (x1 - 23, y2 + 10)],
             4.5, DARK, False)
        for i in range(min(3, self.cfg["fans"] + 1)):
            self.lamps.append((x1 + 8 + i * 7, y1 + 15))
        self.cabinet_anchor = (x1 + cw / 2, y1 + 15)

    def rear_pipework(self, c: Canvas):
        y = self.bottom - self.cfg["body_h"] - self.cfg["shaft_h"] * .36
        x1, x2 = self.body_left - 20, self.body_right + 20
        pipe(c, [(x1, y), (x2, y)], 11 + self.n * .55, shade(STEEL, .81))
        for u in self.units:
            x = u["x"] + u["uw"] * .27
            pipe(c, [(x, y), (x, u["top"] + 35), (x - 9, u["top"] + 18)],
                 max(7, u["uw"] * .085), shade(STEEL, .91))
            flange(c, x, y - 4, False, 9, SILVER)
        # Copper-alloy hot-blast main at the rear/right.
        rx = self.body_right + 15
        pipe(c, [(rx, y + 24), (rx + 20, y + 43), (rx + 20, self.bottom - 45),
                 (rx + 8, self.bottom - 24)], 10 + self.n * .4, (137, 91, 52))
        for yy in (y + 62, self.bottom - 63):
            flange(c, rx + 20, yy, False, 11, (154, 111, 67))

    def weather(self, image: Image.Image) -> Image.Image:
        rng = np.random.default_rng(153 + self.n * 991)
        arr = np.asarray(image).astype(np.int16)
        alpha = arr[:, :, 3:4].copy()
        noise = rng.normal(0, 3.0, arr.shape[:2])[..., None]
        arr[:, :, :3] = np.clip(arr[:, :, :3] + noise, 0, 255)
        # Sparse oxidation flecks are masked to actual machine pixels.
        for _ in range(58 + self.n * 24):
            x = int(rng.integers(max(0, int(self.body_left - 35)),
                                 min(self.w, int(self.body_right + 50))))
            y = int(rng.integers(max(0, int(min(u["top"] for u in self.units))),
                                 min(self.h, int(self.ground + 8))))
            if image.getpixel((x, y))[3] < 190:
                continue
            rx, ry = int(rng.integers(1, 3)), int(rng.integers(2, 6))
            patch = arr[max(0, y - ry):y + ry + 1, max(0, x - rx):x + rx + 1]
            if patch.size:
                rust = np.array((108, 65, 37), dtype=np.int16)
                patch[:, :, :3] = (patch[:, :, :3] * .80 + rust * .20).astype(np.int16)
        # Fine bright scratches make panels read as worn metal at 64 px/tile.
        scratch = Image.new("RGBA", image.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(scratch)
        for _ in range(65 + self.n * 30):
            x = int(rng.integers(int(self.body_left), int(self.body_right)))
            y = int(rng.integers(int(self.bottom - self.cfg["body_h"]), int(self.bottom)))
            if image.getpixel((x, y))[3] < 190:
                continue
            length = int(rng.integers(2, 8))
            sd.line([(x, y), (x + length, y - 1)], fill=(190, 201, 192, 42), width=1)
        image = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
        image.alpha_composite(scratch)
        arr = np.asarray(image).copy()
        arr[:, :, 3] = alpha[:, :, 0]
        return Image.fromarray(arr, "RGBA")

    def base(self) -> Image.Image:
        c = Canvas(self.w, self.h)
        self.foundation(c, False)
        self.rear_pipework(c)
        for stack in self.stacks:
            self.stove(c, stack)
        for i, u in enumerate(self.units):
            self.furnace_unit(c, u, i)
        for x, y, r in self.fans:
            self.fan_housing(c, x, y, r)
        self.cabinet(c)
        self.foundation(c, True)
        return self.weather(c.finish())

    # ---------------------------------------------------------------- animation
    def glow(self, frame: int) -> Image.Image:
        c = Canvas(self.w, self.h)
        pulse = .88 + .09 * math.sin(frame / 8 * TAU) + .03 * math.sin(frame * 2.3)
        for u in self.units:
            x, y1, y2, dw = u["door"]
            # Incandescent bed and individual tongues stay inside the doorway.
            for j in range(8):
                xx = x + (j - 3.5) * dw / 8
                rr = dw * (.060 + .012 * math.sin(frame * .9 + j))
                yy = y2 - 3 + math.sin(j * 1.8 + frame * .7) * 1.5
                c.ellipse((xx - rr, yy - rr * .50, xx + rr, yy + rr * .50),
                          (255, round(103 + 80 * pulse), 15, 235))
            for j in range(4):
                fx = x + (j - 1.5) * dw * .19
                fh = (12 + 7 * math.sin(frame * .78 + j * 1.7)) * pulse
                c.poly([(fx - 4.2, y2), (fx - 2.2, y2 - fh * .48),
                        (fx + .5, y2 - fh), (fx + 4, y2 - fh * .40),
                        (fx + 3, y2)], (255, 183 + j * 12, 48, 225))
            c.line([(x - dw * .33, y2 + 1), (x + dw * .33, y2 + 1)],
                   (255, 126, 28, 190), 2)
        image = c.finish()
        light = Image.new("RGBA", image.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(light)
        for u in self.units:
            x, _, y2, dw = u["door"]
            r = 42 + self.n * 6
            d.ellipse((x - r, y2 - 22, x + r, y2 + 24),
                      (255, 102, 20, round(37 * pulse)))
        image.alpha_composite(light.filter(ImageFilter.GaussianBlur(14)))
        return image

    def fan_blades(self, c: Canvas, x, y, r, angle):
        for i in range(6):
            a = angle + i * TAU / 6
            radial = (math.cos(a), math.sin(a))
            tangent = (-radial[1], radial[0])
            p1 = (x + radial[0] * r * .16 - tangent[0] * r * .10,
                  y + radial[1] * r * .16 - tangent[1] * r * .10)
            p2 = (x + radial[0] * r * .72 - tangent[0] * r * .20,
                  y + radial[1] * r * .72 - tangent[1] * r * .20)
            p3 = (x + radial[0] * r * .78 + tangent[0] * r * .06,
                  y + radial[1] * r * .78 + tangent[1] * r * .06)
            p4 = (x + radial[0] * r * .28 + tangent[0] * r * .18,
                  y + radial[1] * r * .28 + tangent[1] * r * .18)
            c.poly([p1, p2, p3, p4], (119, 137, 136), (34, 43, 43), 1)
            c.line([p1, p2], (185, 201, 196), 1.1)
        c.ellipse((x - r * .18, y - r * .18, x + r * .18, y + r * .18),
                  (143, 160, 157), INK, 1.4)
        bolt(c, x, y, r * .07, SILVER)

    def machinery(self, frame: int) -> Image.Image:
        c = Canvas(self.w, self.h)
        for i, (x, y, r) in enumerate(self.fans):
            self.fan_blades(c, x, y, r * .80, -frame * TAU / 8 * (1 + i * .07))
        for i, u in enumerate(self.units):
            x = u["x"]
            y = u["body_top"] + 2 + math.sin((frame + i * 2) * TAU / 8) * 2
            uw = u["uw"]
            c.rect((x - 13, y - 4, x + 13, y + 4), shade(self.metal2, .88), INK, 1.3, 2)
            c.line([(x, y + 4), (x, y + 13)], SILVER, 3.2)
            c.rect((x - 7, y + 10, x + 7, y + 16), STEEL, INK, 1, 1)
        for i, (x, y) in enumerate(self.lamps):
            on = (frame // 2 + i) % 4 != 0
            color = (91, 224, 130) if i >= len(self.units) else (239, 166, 49)
            if not on:
                color = shade(color, .25)
            c.ellipse((x - 2.4, y - 2.4, x + 2.4, y + 2.4), color, INK, .8)
            if on:
                c.ellipse((x - .8, y - 1.2, x + .4, y + .1), (246, 255, 218, 220))
        return c.finish()

    def smoke(self, frame: int) -> Image.Image:
        c = Canvas(self.w, self.h)
        for i, stack in enumerate(self.stacks):
            x, y = stack["x"], stack["top"] + 1
            for j in range(5):
                phase = (frame / 16 + j / 5 + i * .23) % 1
                yy = y - 15 - phase * (62 + self.n * 11)
                xx = x + math.sin(phase * 5.2 + i * 1.7) * (3 + phase * 17)
                r = (7 + phase * (14 + self.n * 2.5)) * (.85 + j * .05)
                alpha = int((1 - phase) * (27 + self.n * 3))
                c.ellipse((xx - r, yy - r * .62, xx + r, yy + r * .62),
                          (174, 177, 167, alpha))
        return c.finish().filter(ImageFilter.GaussianBlur(2.7))

    def remnants(self) -> Image.Image:
        c = Canvas(self.w, self.h)
        cx, gy, hw = self.cx, self.ground, self.half_base
        c.poly([(cx - hw * .86, gy - 3), (cx, gy - self.base_h * .8),
                (cx + hw * .86, gy - 3), (cx, gy + self.base_h * .72)],
               (48, 56, 54), INK, 2.5)
        rng = random.Random(900 + self.n)
        for i in range(25 + self.n * 9):
            x = rng.uniform(cx - hw * .65, cx + hw * .55)
            y = rng.uniform(gy - 37, gy + 8)
            ww, hh = rng.uniform(8, 28), rng.uniform(5, 15)
            c.poly([(x, y), (x + ww, y - hh * .45), (x + ww * .75, y + hh),
                    (x + 2, y + hh * .7)], shade(self.metal, rng.uniform(.32, .83)), INK, 1.3)
        sx, sy = cx - 35, gy - 22
        c.line([(sx - 30, sy), (sx + 50, sy - 34)], INK, 30 + self.n * 3)
        c.line([(sx - 30, sy), (sx + 50, sy - 34)], shade(self.metal, .55), 24 + self.n * 3)
        for t in (.12, .48, .83):
            x = sx - 30 + 80 * t
            y = sy - 34 * t
            c.line([(x - 4, y - 12), (x + 4, y + 9)], DARK, 4)
        for i in range(5 + self.n):
            x = rng.uniform(cx - hw * .6, cx + hw * .6)
            y = gy + rng.uniform(-5, 16)
            c.poly([(x, y), (x + 8, y - 4), (x + 12, y + 2), (x + 3, y + 6)],
                   (83, 57, 40), INK, 1)
        return c.finish()

    def save(self):
        key = self.key
        base = self.base()
        base.save(ENTITY / f"furnace-{key}-base.png", optimize=True)
        self.shadow().save(ENTITY / f"furnace-{key}-shadow.png", optimize=True)
        self.remnants().save(ENTITY / f"furnace-{key}-remnants.png", optimize=True)
        save_sheet([self.glow(i) for i in range(8)], ENTITY / f"furnace-{key}-glow.png", 4)
        save_sheet([self.machinery(i) for i in range(8)], ENTITY / f"furnace-{key}-machinery.png", 4)
        save_sheet([self.smoke(i) for i in range(16)], ENTITY / f"furnace-{key}-smoke.png", 4)
        return base


def save_sheet(frames: list[Image.Image], path: Path, columns: int):
    w, h = frames[0].size
    rows = math.ceil(len(frames) / columns)
    sheet = Image.new("RGBA", (w * columns, h * rows), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        sheet.alpha_composite(frame, ((i % columns) * w, (i // columns) * h))
    sheet.save(path, optimize=True)


def square_crop(image: Image.Image, box: Sequence[float], size: int) -> Image.Image:
    x1, y1, x2, y2 = box
    side = max(x2 - x1, y2 - y1) * 1.06
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    # Leave a little more room for the charging lips and front hazard rim.
    left, top = cx - side / 2, cy - side / 2
    crop = image.crop((round(left), round(top), round(left + side), round(top + side)))
    return crop.resize((size, size), Image.Resampling.LANCZOS)


def make_icons(art: FurnaceArt, base: Image.Image):
    composite = base.copy()
    composite.alpha_composite(art.glow(2))
    composite.alpha_composite(art.machinery(2))
    bbox = composite.getbbox()
    if not bbox:
        raise RuntimeError(f"empty furnace render: {art.key}")
    x1, y1, x2, y2 = bbox
    icon = square_crop(composite, (x1 + 4, y1 + 4, x2 - 4, y2 - 4), 128)
    icon.save(ICONS / f"furnace-{art.key}.png", optimize=True)
    tech = square_crop(composite, bbox, 256)
    tech.save(TECH / f"blast-furnace-{art.cfg['index']}.png", optimize=True)


# ------------------------------------------------------------------- recipe art
def rock(c: Canvas, x, y, r, color, seed):
    rng = random.Random(seed)
    points = []
    for i in range(8):
        a = i * TAU / 8
        rr = r * rng.uniform(.76, 1.08)
        points.append((x + math.cos(a) * rr, y + math.sin(a) * rr * .78))
    c.poly(points, color, INK, 2.1)
    c.poly([(x - r * .48, y - r * .20), (x - r * .08, y - r * .61),
            (x + r * .36, y - r * .30), (x + r * .10, y + r * .02)],
           shade(color, 1.45))
    c.poly([(x + r * .10, y + r * .02), (x + r * .36, y - r * .30),
            (x + r * .55, y + r * .12), (x + r * .19, y + r * .43)],
           shade(color, .66))
    for _ in range(3):
        px = x + rng.uniform(-.35, .30) * r
        py = y + rng.uniform(-.25, .20) * r
        c.line([(px, py), (px + r * .16, py - 1)], shade(color, 1.7, 150), 1)


def plate(c: Canvas, cx, cy, w, h, metal=(111, 132, 137)):
    top = [(cx - w / 2, cy), (cx + w * .12, cy - h / 2),
           (cx + w / 2, cy - h * .08), (cx + w * .25, cy + h * .42),
           (cx - w * .34, cy + h * .30)]
    c.poly(top, metal, INK, 2.1)
    c.poly([(cx - w * .34, cy + h * .30), (cx + w * .25, cy + h * .42),
            (cx + w * .25, cy + h * .58), (cx - w * .34, cy + h * .46)],
           shade(metal, .52), INK, 1.7)
    c.poly([(cx + w * .25, cy + h * .42), (cx + w / 2, cy - h * .08),
            (cx + w / 2, cy + h * .08), (cx + w * .25, cy + h * .58)],
           shade(metal, .70), INK, 1.7)
    c.line([(cx - w * .29, cy - .5), (cx + w * .10, cy - h * .35),
            (cx + w * .35, cy - h * .08)], shade(metal, 1.55), 2)
    c.line([(cx - w * .15, cy + h * .13), (cx + w * .17, cy + h * .20)],
           shade(metal, .78), 1.2)


def recipe_icon(molten: bool):
    c = Canvas(128, 128, 4)
    # Coal on the left and blue-grey iron ore on the right (2.1 palette).
    rock(c, 25, 27, 14, (43, 48, 48), 11)
    rock(c, 41, 18, 8, (58, 63, 61), 12)
    rock(c, 41, 37, 8, (30, 35, 36), 13)
    rock(c, 91, 26, 13, (72, 102, 111), 14)
    rock(c, 105, 37, 9, (86, 119, 127), 15)
    rock(c, 80, 40, 8, (57, 83, 92), 16)
    # A clear downwards process arrow, readable at recipe-slot size.
    c.line([(62, 38), (62, 51)], (160, 174, 169), 3)
    c.poly([(56, 47), (62, 55), (68, 47)], (160, 174, 169), INK, 1)
    if not molten:
        plate(c, 61, 91, 69, 28, (86, 108, 114))
        plate(c, 68, 79, 65, 27, (108, 131, 138))
        plate(c, 61, 67, 60, 25, (132, 153, 158))
    else:
        # Space Age molten iron uses its distinctive blue/cyan palette.
        c.poly([(29, 68), (98, 68), (89, 108), (39, 108)],
               (59, 75, 80), INK, 2.4)
        c.poly([(73, 70), (96, 70), (89, 105), (76, 105)], shade((59, 75, 80), .51))
        c.ellipse((26, 58, 101, 78), (24, 33, 36), SILVER, 2.3)
        c.ellipse((34, 62, 93, 74), (13, 77, 130), (34, 167, 220), 1.6)
        c.arc((38, 62, 89, 74), 8, 172, (151, 239, 255), 2.4)
        c.poly([(69, 71), (82, 71), (77, 89), (71, 92)], (31, 146, 214))
        c.poly([(73, 72), (78, 72), (75, 85), (72, 87)], (166, 241, 255))
        c.ellipse((66, 90, 82, 109), (30, 140, 205, 235))
        c.ellipse((70, 93, 77, 102), (143, 231, 255, 235))
    c.finish().save(ICONS / ("recipe-molten-iron.png" if molten else "recipe-iron-plates.png"),
                    optimize=True)


def reflection():
    """Small original blurred silhouette used by the water-reflection pass."""
    small = Image.open(ENTITY / "furnace-small-base.png").convert("RGBA")
    alpha = small.getchannel("A").resize((24, 24), Image.Resampling.LANCZOS)
    alpha = alpha.point(lambda value: round(value * 0.24))
    image = Image.new("RGBA", (24, 24), (29, 43, 44, 0))
    image.putalpha(alpha)
    image.save(ENTITY / "furnace-reflection.png", optimize=True)


def thumbnail():
    """A clean mod-page showcase assembled only from generated art."""
    size = 512
    image = Image.new("RGBA", (size, size), (24, 33, 35, 255))
    bg = ImageDraw.Draw(image)
    for y in range(size):
        t = y / size
        bg.line([(0, y), (size, y)], fill=mix((37, 52, 53), (17, 24, 26), t))
    # Subtle grid and warm furnace glow, not copied game artwork.
    grid = Image.new("RGBA", image.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(-size, size * 2, 48):
        gd.line([(x, 0), (x + size, size)], fill=(116, 143, 137, 13), width=1)
        gd.line([(x, size), (x + size, 0)], fill=(116, 143, 137, 10), width=1)
    image.alpha_composite(grid)
    large = Image.open(ENTITY / "furnace-large-base.png").convert("RGBA")
    glow = Image.open(ENTITY / "furnace-large-glow.png").convert("RGBA")
    glow = glow.crop((0, 0, large.width, large.height))
    large.alpha_composite(glow)
    bbox = large.getbbox()
    large = large.crop((max(0, bbox[0] - 16), max(0, bbox[1] - 16),
                        min(large.width, bbox[2] + 16), min(large.height, bbox[3] + 16)))
    large.thumbnail((480, 408), Image.Resampling.LANCZOS)
    image.alpha_composite(large, ((size - large.width) // 2, 62 + (408 - large.height) // 2))
    image.convert("RGB").save(ROOT / "thumbnail.png", optimize=True)


def write_metrics():
    lines = ["-- Generated by tools/generate_graphics.py. Do not edit by hand.",
             "-- 64 source pixels per tile; prototypes draw at scale 0.5.",
             "return {"]
    for key, cfg in TIERS.items():
        shift_y = (cfg["h"] / 2 - cfg["ground"]) / 64
        art = FurnaceArt(key)
        cx, cy = (art.cabinet_rect[0] + art.cabinet_rect[2]) / 2, art.cabinet_rect[1] + 15
        circuit_x = (cx - cfg["w"] / 2) / 64
        circuit_y = (cy - cfg["ground"]) / 64
        top = min(u["top"] for u in art.units)
        extension = math.ceil(((cfg["ground"] - top) / 64 + .75) * 2) / 2
        lines.append(f'  {key} = {{width = {cfg["w"]}, height = {cfg["h"]}, '
                     f'shift = {{0.0, {shift_y:.6f}}}, '
                     f'circuit_offset = {{{circuit_x:.6f}, {circuit_y:.6f}}}, '
                     f'drawing_extension = {extension:.1f}}},')
    lines += ["}", ""]
    (ROOT / "prototypes" / "sprite-metrics.lua").write_text("\n".join(lines), encoding="utf-8")


def main():
    for key in TIERS:
        art = FurnaceArt(key)
        base = art.save()
        make_icons(art, base)
        print(f"generated {key}: {art.w}x{art.h}")
    recipe_icon(False)
    recipe_icon(True)
    reflection()
    thumbnail()
    write_metrics()


if __name__ == "__main__":
    main()
