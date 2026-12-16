#!/usr/bin/env python3
"""Procedural, original Factorio-style graphics for Tat's Blast Furnaces.

All sprites are drawn from geometric primitives. No Wube raster artwork is
copied or recoloured. Pillow is only needed to regenerate the shipped PNGs.
"""
from __future__ import annotations

import json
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

TIERS = {
    "small": {
        "n": 3, "w": 360, "h": 460, "ground": 382, "body_w": 176,
        "body_h": 104, "shaft_h": 116, "units": 1, "stoves": 1,
        "fans": 1, "metal": (82, 102, 107), "rust": (121, 76, 48),
        "accent": (224, 142, 48), "shift_y": -0.80,
    },
    "medium": {
        "n": 5, "w": 520, "h": 650, "ground": 558, "body_w": 288,
        "body_h": 146, "shaft_h": 164, "units": 2, "stoves": 2,
        "fans": 2, "metal": (79, 96, 94), "rust": (126, 79, 45),
        "accent": (238, 157, 52), "shift_y": -1.10,
    },
    "large": {
        "n": 7, "w": 700, "h": 850, "ground": 748, "body_w": 400,
        "body_h": 188, "shaft_h": 214, "units": 3, "stoves": 2,
        "fans": 3, "metal": (88, 88, 80), "rust": (133, 78, 43),
        "accent": (255, 174, 55), "shift_y": -1.35,
    },
}


def rgba(color: Color, alpha: int | None = None) -> tuple[int, int, int, int]:
    return (*color[:3], color[3] if alpha is None and len(color) > 3 else (alpha if alpha is not None else 255))


def shade(color: Color, factor: float, alpha: int | None = None) -> Color:
    rgb = tuple(max(0, min(255, round(c * factor))) for c in color[:3])
    a = alpha if alpha is not None else (color[3] if len(color) > 3 else 255)
    return (*rgb, a)


def mix(a: Color, b: Color, t: float) -> Color:
    return tuple(round(x * (1 - t) + y * t) for x, y in zip(a[:3], b[:3])) + (255,)


class Canvas:
    def __init__(self, w: int, h: int, ss: int = SS):
        self.w, self.h, self.ss = w, h, ss
        self.image = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
        self.draw = ImageDraw.Draw(self.image)

    def _xy(self, xy: Sequence[float]):
        return tuple(round(v * self.ss) for v in xy)

    def _width(self, width: float):
        return max(1, round(width * self.ss))

    def rect(self, xy, fill, outline=None, width=1, radius=0):
        box = self._xy(xy)
        if radius:
            self.draw.rounded_rectangle(box, radius=round(radius * self.ss), fill=fill,
                                        outline=outline, width=self._width(width))
        else:
            self.draw.rectangle(box, fill=fill, outline=outline, width=self._width(width))

    def poly(self, points: Iterable[Point], fill: Color, outline: Color | None = None, width=1.6):
        pts = [self._xy(p) for p in points]
        self.draw.polygon(pts, fill=fill)
        if outline:
            self.draw.line(pts + [pts[0]], fill=outline, width=self._width(width), joint="curve")

    def gradient_poly(self, points: Sequence[Point], top: Color, bottom: Color,
                      outline: Color | None = None, width=1.6, horizontal=False):
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)
        mask = Image.new("L", self.image.size, 0)
        md = ImageDraw.Draw(mask)
        md.polygon([self._xy(p) for p in points], fill=255)
        grad = Image.new("RGBA", self.image.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(grad)
        steps = max(1, int((x2 - x1) if horizontal else (y2 - y1)) + 1)
        for i in range(steps):
            t = i / max(1, steps - 1)
            c = mix(top, bottom, t)
            if horizontal:
                x = x1 + i
                gd.line([(round(x * self.ss), round(y1 * self.ss)),
                         (round((x + 1.5) * self.ss), round(y2 * self.ss))],
                        fill=c, width=self.ss * 2)
            else:
                y = y1 + i
                gd.line([(round(x1 * self.ss), round(y * self.ss)),
                         (round(x2 * self.ss), round(y * self.ss))],
                        fill=c, width=self.ss * 2)
        self.image = Image.composite(grad, self.image, mask)
        self.draw = ImageDraw.Draw(self.image)
        if outline:
            pts = [self._xy(p) for p in points]
            self.draw.line(pts + [pts[0]], fill=outline, width=self._width(width), joint="curve")

    def line(self, points: Sequence[Point], fill: Color, width=1):
        pts = [self._xy(p) for p in points]
        self.draw.line(pts, fill=fill, width=self._width(width), joint="curve")
        if len(points) > 2:
            r = width / 2
            for x, y in points[1:-1]:
                self.ellipse((x - r, y - r, x + r, y + r), fill)

    def ellipse(self, xy, fill, outline=None, width=1):
        self.draw.ellipse(self._xy(xy), fill=fill, outline=outline, width=self._width(width))

    def arc(self, xy, start, end, fill, width=1):
        self.draw.arc(self._xy(xy), start, end, fill=fill, width=self._width(width))

    def finish(self) -> Image.Image:
        return self.image.resize((self.w, self.h), Image.Resampling.LANCZOS)


def bolt(c: Canvas, x, y, r=2.1, light=(174, 181, 172), dark=(25, 30, 30)):
    c.ellipse((x - r, y - r, x + r, y + r), dark)
    c.ellipse((x - r * .62, y - r * .68, x + r * .45, y + r * .35), light)
    c.line([(x - r * .35, y), (x + r * .35, y)], shade(light, .55), .7)


def bolt_row(c: Canvas, x1, x2, y, step=15, r=1.8):
    x = x1
    while x <= x2 + .1:
        bolt(c, x, y, r)
        x += step


def pipe(c: Canvas, points: Sequence[Point], width=12, color=(91, 105, 107), joints=True):
    c.line(points, (19, 24, 25, 255), width + 4)
    c.line(points, shade(color, .43), width + 1.5)
    c.line(points, color, width)
    c.line([(x - width * .13, y - width * .16) for x, y in points], shade(color, 1.43), max(1.4, width * .17))
    c.line([(x + width * .20, y + width * .20) for x, y in points], shade(color, .65), max(1, width * .10))
    if joints:
        for x, y in points[1:-1]:
            c.ellipse((x - width * .57, y - width * .57, x + width * .57, y + width * .57),
                      shade(color, .72), (25, 31, 32), 1.5)
            c.arc((x - width * .43, y - width * .43, x + width * .43, y + width * .43),
                  195, 325, shade(color, 1.4), max(1, width * .12))


def flange(c: Canvas, x, y, horizontal=True, size=12, color=(105, 117, 115)):
    if horizontal:
        c.rect((x - size, y - 4.5, x + size, y + 4.5), shade(color, .62), (23, 28, 29), 1.4, 2)
        c.rect((x - size + 2, y - 2.5, x + size - 2, y + 2.5), color)
        for dx in (-size * .65, size * .65):
            bolt(c, x + dx, y, 1.5)
    else:
        c.rect((x - 4.5, y - size, x + 4.5, y + size), shade(color, .62), (23, 28, 29), 1.4, 2)
        c.rect((x - 2.5, y - size + 2, x + 2.5, y + size - 2), color)
        for dy in (-size * .65, size * .65):
            bolt(c, x, y + dy, 1.5)


def cylinder(c: Canvas, x, top, bottom, width, metal, depth=12):
    left, right = x - width / 2, x + width / 2
    c.gradient_poly([(left, top + depth * .35), (right, top + depth * .35),
                     (right, bottom), (left, bottom)], shade(metal, .72), shade(metal, .40))
    c.gradient_poly([(x, top + depth * .35), (right, top + depth * .35),
                     (right, bottom), (x, bottom)], shade(metal, .83), shade(metal, .48), horizontal=True)
    c.ellipse((left, top - depth * .25, right, top + depth * .95), shade(metal, 1.08),
              (25, 31, 32), 2)
    c.ellipse((left + 5, top + depth * .05, right - 5, top + depth * .63),
              shade(metal, .35), shade(metal, .8), 1)
    c.line([(left + width * .15, top + depth * .8), (left + width * .15, bottom - 6)],
           shade(metal, 1.35), max(2, width * .055))
    c.line([(right - width * .12, top + depth * .8), (right - width * .12, bottom - 4)],
           shade(metal, .38), max(2, width * .08))


def gear(c: Canvas, x, y, radius, angle, color=(105, 117, 116), teeth=10):
    for i in range(teeth):
        a = angle + i * TAU / teeth
        tx, ty = x + math.cos(a) * radius * .91, y + math.sin(a) * radius * .91
        c.rect((tx - radius * .14, ty - radius * .14, tx + radius * .14, ty + radius * .14),
               shade(color, .78), (29, 35, 36), 1, radius * .035)
    c.ellipse((x - radius * .83, y - radius * .83, x + radius * .83, y + radius * .83),
              shade(color, .48), (22, 28, 29), 2)
    c.ellipse((x - radius * .66, y - radius * .66, x + radius * .66, y + radius * .66),
              color, shade(color, .55), 2)
    for i in range(5):
        a = angle + i * TAU / 5
        c.line([(x + math.cos(a) * radius * .18, y + math.sin(a) * radius * .18),
                (x + math.cos(a) * radius * .55, y + math.sin(a) * radius * .55)],
               (36, 43, 44), radius * .16)
    c.ellipse((x - radius * .20, y - radius * .20, x + radius * .20, y + radius * .20),
              shade(color, 1.35), (27, 33, 34), 2)
    bolt(c, x, y, radius * .07, (185, 190, 178))


class FurnaceArt:
    def __init__(self, key: str):
        self.key = key
        self.cfg = TIERS[key]
        self.n = self.cfg["n"]
        self.w, self.h = self.cfg["w"], self.cfg["h"]
        self.g = self.cfg["ground"]
        self.cx = self.w / 2 - 3
        self.bw = self.cfg["body_w"]
        self.x1, self.x2 = self.cx - self.bw / 2, self.cx + self.bw / 2
        self.bottom = self.g - 27
        self.body_top = self.bottom - self.cfg["body_h"]
        self.metal = self.cfg["metal"]
        self.dark = (38, 46, 48)
        self.edge = (22, 27, 28)
        self.units: list[dict] = []
        self.stacks: list[Point] = []
        self.fans: list[tuple[float, float, float]] = []
        self.lamps: list[Point] = []
        self.pistons: list[dict] = []
        self._layout()

    def _layout(self):
        count = self.cfg["units"]
        spacing = self.bw / (count + .65)
        uw = {1: self.bw * .57, 2: self.bw * .40, 3: self.bw * .285}[count]
        for i in range(count):
            x = self.cx + (i - (count - 1) / 2) * spacing
            bh = self.cfg["body_h"] * (1.08 if self.n == 7 and i == 1 else 1)
            sh = self.cfg["shaft_h"] * (1.10 if self.n == 7 and i == 1 else 1)
            top = self.body_top - (bh - self.cfg["body_h"]) - sh
            unit = {"x": x, "uw": uw, "bh": bh, "sh": sh, "body_top": self.bottom - bh,
                    "top": top, "door_w": uw * .47, "door_h": 42 + self.n * 5}
            self.units.append(unit)
        for i in range(self.cfg["stoves"]):
            if self.n == 3:
                x = self.x1 - 23
            elif self.n == 5:
                x = self.x1 + 28 if i == 0 else self.x2 - 25
            else:
                x = self.x1 + 35 if i == 0 else self.x2 - 35
            self.stacks.append((x, self.body_top - self.cfg["shaft_h"] * .60 - i * 8))
        for i in range(self.cfg["fans"]):
            if self.n == 3:
                x, y, r = self.x1 - 23, self.bottom - 76, 24
            elif self.n == 5:
                x = self.x1 - 20 + i * 44
                y, r = self.bottom - self.cfg["body_h"] - 18, 20
            else:
                x = self.x1 + 30 + i * 48
                y, r = self.bottom - self.cfg["body_h"] - 23, 22
            self.fans.append((x, y, r))

    # ------------------------------------------------------------------ base
    def shadow(self) -> Image.Image:
        c = Canvas(self.w, self.h)
        c.ellipse((self.x1 - 35, self.g - 20, self.x2 + 65, self.g + 28), (13, 17, 18, 110))
        c.poly([(self.x1 + 15, self.body_top - 80), (self.x2 + 20, self.body_top - 55),
                (self.x2 + 72, self.g + 4), (self.x2 + 20, self.g + 18),
                (self.x2 + 5, self.bottom)], (14, 18, 19, 65))
        image = c.finish()
        return image.filter(ImageFilter.GaussianBlur(5))

    def foundation(self, c: Canvas, front=True):
        d = 30 + self.n * 3
        if not front:
            c.poly([(self.x1 - 17, self.bottom - 7), (self.x2 + 17, self.bottom - 7),
                    (self.x2 + 17 + d, self.bottom - 27), (self.x1 - 17 + d, self.bottom - 27)],
                   (74, 80, 77), self.edge, 2.5)
            for i in range(self.n + 1):
                x = self.x1 - 10 + i * (self.bw + 20) / self.n
                c.line([(x, self.bottom - 9), (x + d * .7, self.bottom - 25)], (105, 108, 98), 1.3)
            return
        y1, y2 = self.bottom - 4, self.g + 7
        c.gradient_poly([(self.x1 - 20, y1), (self.x2 + 20, y1), (self.x2 + 20, y2),
                         (self.x1 - 20, y2)], (69, 74, 72), (40, 46, 47), self.edge, 2.5)
        c.poly([(self.x2 + 20, y1), (self.x2 + 20 + d, y1 - 20), (self.x2 + 20 + d, y2 - 18),
                (self.x2 + 20, y2)], shade(self.metal, .43), self.edge, 2)
        c.line([(self.x1 - 16, y1 + 3), (self.x2 + 15, y1 + 3)], (129, 132, 119), 2)
        count = self.n * 3
        stripe_w = (self.bw + 34) / count
        for i in range(count):
            x = self.x1 - 16 + i * stripe_w
            c.poly([(x, y2 - 14), (x + stripe_w * .90, y2 - 14),
                    (x + stripe_w * .63, y2 - 3), (x - stripe_w * .22, y2 - 3)],
                   (181, 128, 39) if i % 2 == 0 else (42, 46, 44))
        bolt_row(c, self.x1 - 8, self.x2 + 8, y1 + 10, 19, 1.7)
        for i in range(self.n * 2):
            x = self.x1 - 10 + i * (self.bw + 20) / (self.n * 2)
            c.line([(x, y2), (x - 3, y2 + 9)], (27, 32, 32), 3)

    def stove(self, c: Canvas, x: float, top: float, width: float, height: float):
        bottom = self.bottom - 12
        metal = shade(self.metal, .88)
        pipe(c, [(x + width * .28, top + 20), (x + width * .55, top + 5),
                (x + width * .55, top - 30)], max(8, width * .12), shade(metal, .85))
        cylinder(c, x, top, bottom, width, metal, 14)
        # Domed crown and bands.
        c.ellipse((x - width * .49, top - width * .37, x + width * .49, top + width * .30),
                  shade(metal, 1.02), self.edge, 2)
        c.arc((x - width * .40, top - width * .29, x + width * .40, top + width * .19),
              190, 335, shade(metal, 1.45), 2)
        for f in (.18, .48, .78):
            y = top + (bottom - top) * f
            c.rect((x - width * .52, y - 4, x + width * .52, y + 4),
                   shade(metal, .60), self.edge, 1.3, 1)
            bolt_row(c, x - width * .38, x + width * .38, y, 15, 1.4)
        c.rect((x - width * .18, top + 35, x + width * .18, top + 57),
               (31, 40, 42), shade(metal, 1.15), 1.5, 2)
        for k in range(3):
            c.line([(x - width * .13, top + 41 + k * 5),
                    (x + width * .13, top + 41 + k * 5)], (103, 119, 119), 1.5)

    def rear_pipes(self, c: Canvas):
        y = self.body_top - self.cfg["shaft_h"] * .48
        pipe(c, [(self.x1 - 35, y), (self.x2 + 22, y)], 12 + self.n, shade(self.metal, .83))
        for u in self.units:
            x = u["x"] + u["uw"] * .24
            pipe(c, [(x, y), (x, u["top"] + 28), (x - 10, u["top"] + 12)],
                 max(8, u["uw"] * .10), shade(self.metal, .95))
            flange(c, x, y - 8, False, 10, shade(self.metal, 1.2))
        x = self.x2 + 24
        pipe(c, [(x, y), (x + 25, y + 26), (x + 25, self.bottom - 38),
                 (x + 10, self.bottom - 18)], 13 + self.n, shade(self.metal, .76))
        for yy in (y + 60, self.bottom - 70):
            flange(c, x + 25, yy, False, 13, shade(self.metal, 1.15))

    def furnace_unit(self, c: Canvas, u: dict, index: int):
        x, uw = u["x"], u["uw"]
        top, bt, bottom = u["top"], u["body_top"], self.bottom
        d = 13 + self.n
        left, right = x - uw / 2, x + uw / 2
        # Right-facing side of the lower hearth.
        c.poly([(right, bt), (right + d, bt - 12), (right + d, bottom - 12), (right, bottom)],
               shade(self.metal, .43), self.edge, 2)
        # Refractory hearth and steel shell.
        c.gradient_poly([(left, bt), (right, bt), (right, bottom), (left, bottom)],
                        shade(self.metal, .91), shade(self.metal, .51), self.edge, 2.3)
        brick_top = bt + u["bh"] * .43
        c.rect((left + 4, brick_top, right - 4, bottom - 4), (65, 52, 43))
        row_h = 12
        row = 0
        for yy in np.arange(brick_top + 2, bottom - 7, row_h):
            offset = 0 if row % 2 == 0 else 13
            for xx in np.arange(left + 6 - offset, right - 7, 26):
                xx = float(xx)
                bw = min(23, right - 7 - xx)
                if bw < 5:
                    continue
                variation = ((int(xx) // 7 + row) % 4) * 5
                c.rect((xx, float(yy), xx + bw, float(yy) + row_h - 2),
                       (96 + variation, round(67 + variation * .55), round(49 + variation * .35)))
                c.line([(xx + 2, float(yy) + 2), (xx + bw - 2, float(yy) + 2)],
                       (139, 102, 72, 90), 1)
            row += 1
        # Upper bosh / stack, with a real side face and tapered silhouette.
        y0 = bt + 12
        sh = u["sh"]
        shoulder = y0 - sh * .54
        ytop = top + 12
        p_front = [(left, y0), (right, y0), (x + uw * .35, shoulder),
                   (x + uw * .28, ytop), (x - uw * .28, ytop),
                   (x - uw * .35, shoulder)]
        p_side = [(right, y0), (right + d, y0 - 12), (x + uw * .35 + d, shoulder - 12),
                  (x + uw * .28 + d, ytop - 12), (x + uw * .28, ytop),
                  (x + uw * .35, shoulder)]
        c.gradient_poly(p_side, shade(self.metal, .53), shade(self.metal, .31), self.edge, 2)
        c.gradient_poly(p_front, shade(self.metal, 1.02), shade(self.metal, .61), self.edge, 2.3)
        # Broad vertical plates and highlights.
        for f in (-.22, .0, .22):
            xx = x + uw * f
            c.line([(xx, y0 - 8), (x + (xx - x) * .72, ytop + 13)],
                   shade(self.metal, 1.19, 105), max(1.2, uw * .018))
        for fraction in (.10, .47, .82):
            yy = y0 - (y0 - ytop) * fraction
            half = uw * (.50 - .21 * fraction)
            c.poly([(x - half, yy), (x + half, yy), (x + half - 2, yy + 8),
                    (x - half + 2, yy + 8)], shade(self.metal, .44), self.edge, 1.4)
            c.line([(x - half + 4, yy + 1), (x + half - 4, yy + 1)],
                   shade(self.metal, 1.32), 1.5)
            if fraction != .47:
                for bx in np.arange(x - half + 9, x + half - 5, 16):
                    bolt(c, float(bx), yy + 4, 1.45)
        # Charging mouth / cap.
        c.ellipse((x - uw * .32, top - 2, x + uw * .32, top + 19),
                  shade(self.metal, .74), self.edge, 2.2)
        c.ellipse((x - uw * .25, top + 2, x + uw * .25, top + 14),
                  (19, 24, 25), shade(self.metal, 1.28), 2)
        c.arc((x - uw * .28, top, x + uw * .28, top + 16), 190, 340,
              shade(self.metal, 1.50), 2)
        # Hearth door, frame and bolts.
        dw, dh = u["door_w"], u["door_h"]
        dy2 = bottom - 18
        dy1 = dy2 - dh
        c.rect((x - dw / 2 - 6, dy1 - 6, x + dw / 2 + 6, dy2 + 5),
               shade(self.metal, .62), (28, 32, 31), 2.2, 7)
        c.rect((x - dw / 2, dy1, x + dw / 2, dy2), (16, 20, 20),
               shade((151, 132, 99), .75), 2, dw * .22)
        c.rect((x - dw * .34, dy1 + 8, x + dw * .34, dy1 + 13),
               (72, 71, 59), (28, 31, 29), 1, 2)
        for k in range(2):
            yy = dy1 + 19 + k * 8
            c.line([(x - dw * .31, yy), (x + dw * .31, yy)], (48, 47, 39), 3)
        for bx in (x - dw / 2 - 3, x + dw / 2 + 3):
            for yy in (dy1 + 3, dy2 - 2):
                bolt(c, bx, yy, 1.6)
        u.update(door=(x, dy1, dy2, dw), lamp=(x + uw * .30, bt + 18))
        self.lamps.append((x + uw * .30, bt + 18))
        # Feed chute and a mechanical ram above each door.
        hx = left - 9
        hy = bt + 10
        c.poly([(hx - 24, hy - 8), (hx + 13, hy - 8), (hx + 8, hy + 25),
                (hx - 15, hy + 25)], shade(self.metal, .69), self.edge, 2)
        c.rect((hx - 27, hy - 13, hx + 16, hy - 5), shade(self.metal, .90), self.edge, 1.8)
        c.line([(hx - 17, hy - 4), (hx - 12, hy + 17)], shade(self.metal, 1.30), 2)
        self.pistons.append({"x": x, "y": bt - 13, "length": 13 + self.n})
        # Tier-specific painted tally marks.
        for k in range(index + 1):
            c.rect((x - 8 + k * 7, top + 25, x - 4 + k * 7, top + 30),
                   self.cfg["accent"], None, 1, 1)

    def walkways(self, c: Canvas):
        for u in self.units:
            x, uw = u["x"], u["uw"]
            y = u["body_top"] - u["sh"] * .29
            half = uw * .58
            c.line([(x - half, y), (x + half, y)], (28, 34, 35), 7)
            c.line([(x - half, y - 2), (x + half, y - 2)], (111, 119, 112), 2)
            for xx in np.arange(x - half, x + half + 1, 13):
                c.line([(float(xx), y - 2), (float(xx), y - 18)], (43, 51, 51), 2)
            c.line([(x - half, y - 17), (x + half, y - 17)], (102, 113, 109), 1.6)

    def fan_housing(self, c: Canvas, x, y, r):
        pipe(c, [(x - r - 18, y + 5), (x - r - 4, y + 5)], 12, shade(self.metal, .75))
        c.ellipse((x - r - 5, y - r - 5, x + r + 5, y + r + 5),
                  (30, 37, 38), shade(self.metal, 1.05), 3)
        c.ellipse((x - r, y - r, x + r, y + r), (17, 23, 25), shade(self.metal, .58), 2)
        for a in (0, TAU / 3, TAU * 2 / 3):
            bolt(c, x + math.cos(a) * (r + 1), y + math.sin(a) * (r + 1), 1.8)

    def cabinet(self, c: Canvas):
        cw = 30 + self.n * 2
        x1 = self.x2 + 9
        y1 = self.bottom - 100
        x2, y2 = x1 + cw, y1 + 66
        c.poly([(x2, y1), (x2 + 10, y1 - 8), (x2 + 10, y2 - 8), (x2, y2)],
               shade(self.metal, .39), self.edge, 2)
        c.rect((x1, y1, x2, y2), shade(self.metal, .66), self.edge, 2.2, 3)
        c.rect((x1 + 5, y1 + 7, x2 - 5, y1 + 28), (22, 32, 35),
               shade(self.metal, 1.12), 1.3, 2)
        c.rect((x1 + 9, y1 + 11, x2 - 9, y1 + 23), (30, 57, 54))
        for i in range(4):
            yy = y1 + 37 + i * 6
            c.line([(x1 + 7, yy), (x2 - 7, yy)], (103, 113, 108), 2)
        pipe(c, [(x1 + 7, y2), (x1 + 7, y2 + 14), (self.x2 - 7, y2 + 14)],
             5, (38, 45, 45), False)
        for i in range(self.cfg["fans"] + 1):
            lx = x1 + 8 + i * 7
            self.lamps.append((lx, y1 + 18))

    def weather(self, image: Image.Image) -> Image.Image:
        # Fine deterministic variation only inside existing pixels; avoids the
        # "white confetti" problem of unclipped random scratches.
        rng = np.random.default_rng(153 + self.n * 991)
        arr = np.asarray(image).astype(np.int16)
        alpha = arr[:, :, 3:4]
        noise = rng.normal(0, 3.4, arr.shape[:2])[..., None]
        arr[:, :, :3] = np.clip(arr[:, :, :3] + noise, 0, 255)
        # Sparse rust flecks, masked to the machine silhouette.
        for _ in range(110 + self.n * 55):
            x = int(rng.integers(max(0, int(self.x1 - 30)), min(self.w, int(self.x2 + 35))))
            y = int(rng.integers(max(0, int(self.body_top - 30)), min(self.h, int(self.g))))
            if image.getpixel((x, y))[3] > 180:
                rx = int(rng.integers(1, 5))
                ry = int(rng.integers(1, 3))
                patch = arr[max(0, y-ry):y+ry+1, max(0, x-rx):x+rx+1]
                if patch.size:
                    rust = np.array(self.cfg["rust"], dtype=np.int16)
                    patch[:, :, :3] = (patch[:, :, :3] * .60 + rust[:3] * .40).astype(np.int16)
        arr[:, :, 3:4] = alpha
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")

    def base(self) -> Image.Image:
        c = Canvas(self.w, self.h)
        self.foundation(c, False)
        self.rear_pipes(c)
        for i, (x, top) in enumerate(self.stacks):
            width = {3: 42, 5: 46, 7: 50}[self.n]
            self.stove(c, x, top, width, self.bottom - top - 15)
        for i, u in enumerate(self.units):
            self.furnace_unit(c, u, i)
        self.walkways(c)
        for x, y, r in self.fans:
            self.fan_housing(c, x, y, r)
        self.cabinet(c)
        self.foundation(c, True)
        return self.weather(c.finish())

    # ------------------------------------------------------------- animation
    def glow(self, frame: int) -> Image.Image:
        c = Canvas(self.w, self.h)
        pulse = .84 + .12 * math.sin(frame / 8 * TAU) + .04 * math.sin(frame * 2.1)
        for u in self.units:
            x, y1, y2, dw = u["door"]
            for j in range(9):
                xx = x + (j - 4) * dw * .085
                yy = y2 - 9 + math.sin(j * 1.9 + frame * .65) * 2
                rr = dw * (.075 + .018 * math.sin(frame * .8 + j))
                c.ellipse((xx - rr, yy - rr * .55, xx + rr, yy + rr * .55),
                          (255, round(105 + 85 * pulse), 18, 235))
            for j in range(4):
                fx = x + (j - 1.5) * dw * .17
                fh = (12 + 8 * math.sin(frame * .75 + j * 1.7)) * pulse
                c.poly([(fx - 5, y2 - 10), (fx - 2, y2 - 21 - fh * .45),
                        (fx + 1, y2 - 17 - fh), (fx + 5, y2 - 13),
                        (fx + 3, y2 - 8)], (255, 183 + j * 10, 55, 215))
            c.line([(x - dw * .30, y1 + 20), (x + dw * .30, y1 + 20)],
                   (255, 102, 24, 150), 2.2)
        image = c.finish()
        light = Image.new("RGBA", image.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(light)
        for u in self.units:
            x, _, y2, dw = u["door"]
            r = 48 + self.n * 9
            d.ellipse((x - r, y2 - 24, x + r, y2 + 24),
                      (255, 102, 22, round(42 * pulse)))
        light = light.filter(ImageFilter.GaussianBlur(15))
        image.alpha_composite(light)
        return image

    def machinery(self, frame: int) -> Image.Image:
        c = Canvas(self.w, self.h)
        for i, (x, y, r) in enumerate(self.fans):
            angle = -frame * TAU / 8 * (1 + i * .06)
            gear(c, x, y, r * .77, angle, shade(self.metal, 1.25), 8 + self.n)
        for i, p in enumerate(self.pistons):
            offset = math.sin((frame + i * 2) * TAU / 8) * 3
            x, y, length = p["x"], p["y"] + offset, p["length"]
            c.rect((x - 13, y - 5, x + 13, y + 5), shade(self.metal, .80), self.edge, 1.5, 2)
            c.line([(x, y + 4), (x, y + length)], (164, 174, 168), 4)
            c.rect((x - 8, y + length - 3, x + 8, y + length + 5),
                   shade(self.metal, 1.05), self.edge, 1.2, 1)
        for i, (x, y) in enumerate(self.lamps):
            on = (frame // 2 + i) % 4 != 0
            if i >= len(self.lamps) - self.cfg["fans"] - 1:
                color = (91, 224, 130) if on else (35, 54, 46)
            else:
                color = (239, 166, 49) if on else (53, 47, 33)
            c.ellipse((x - 2.3, y - 2.3, x + 2.3, y + 2.3), color, (20, 27, 26), 1)
            if on:
                c.ellipse((x - .8, y - 1.1, x + .5, y + .2), (246, 255, 211, 210))
        return c.finish()

    def smoke(self, frame: int) -> Image.Image:
        c = Canvas(self.w, self.h)
        for i, (x, top) in enumerate(self.stacks):
            for j in range(5):
                phase = (frame / 16 + j / 5 + i * .21) % 1
                y = top - 28 - phase * (65 + self.n * 15)
                xx = x + math.sin(phase * 5 + i * 1.7) * (4 + phase * 18)
                r = (8 + phase * (17 + self.n * 3)) * (.85 + j * .06)
                alpha = int((1 - phase) * (32 + self.n * 4))
                c.ellipse((xx - r, y - r * .65, xx + r, y + r * .65),
                          (177, 178, 166, alpha))
        return c.finish().filter(ImageFilter.GaussianBlur(3.2))

    def remnants(self) -> Image.Image:
        c = Canvas(self.w, self.h)
        c.poly([(self.x1 - 20, self.g - 22), (self.x2 + 25, self.g - 22),
                (self.x2 + 12, self.g + 9), (self.x1 - 14, self.g + 9)],
               (51, 57, 56), self.edge, 3)
        rng = random.Random(900 + self.n)
        for i in range(22 + self.n * 9):
            x = rng.uniform(self.x1 - 10, self.x2 - 10)
            y = rng.uniform(self.g - 50, self.g - 12)
            ww, hh = rng.uniform(9, 31), rng.uniform(5, 17)
            c.poly([(x, y), (x + ww, y - hh * .4), (x + ww * .8, y + hh), (x + 3, y + hh * .7)],
                   shade(self.metal, rng.uniform(.34, .85)), self.edge, 1.4)
        sx, sy = self.x1 + self.bw * .38, self.g - 35
        c.line([(sx - 35, sy - 4), (sx + 55, sy - 42)], self.edge, 34 + self.n * 4)
        c.line([(sx - 35, sy - 4), (sx + 55, sy - 42)], shade(self.metal, .58), 27 + self.n * 4)
        for t in (.1, .5, .85):
            x = sx - 35 + 90 * t
            y = sy - 4 - 38 * t
            c.line([(x - 4, y - 13), (x + 5, y + 11)], (37, 43, 44), 4)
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


def crop_square(image: Image.Image, box: tuple[float, float, float, float], size: int) -> Image.Image:
    x1, y1, x2, y2 = box
    w, h = x2 - x1, y2 - y1
    side = max(w, h) * 1.08
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    box2 = (cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2)
    return image.crop(tuple(round(v) for v in box2)).resize((size, size), Image.Resampling.LANCZOS)


def make_icons(art: FurnaceArt, base: Image.Image):
    cfg = art.cfg
    # Item icons concentrate on the hearth and charging stack, not empty sky.
    box = (art.x1 - 42, min(u["top"] + art.cfg["shaft_h"] * .38 for u in art.units) - 15,
           art.x2 + 48, art.g + 15)
    glow = art.glow(2)
    composite = base.copy()
    composite.alpha_composite(glow)
    crop_square(composite, box, 128).save(ICONS / f"furnace-{art.key}.png", optimize=True)
    full = base.copy()
    full.alpha_composite(glow)
    bbox = full.getbbox()
    if bbox:
        crop_square(full, bbox, 256).save(TECH / f"blast-furnace-{ {'small':1,'medium':2,'large':3}[art.key] }.png",
                                         optimize=True)


def rock(c: Canvas, x, y, r, color, seed=0):
    rng = random.Random(seed)
    pts = []
    for i in range(7):
        a = i * TAU / 7
        rr = r * rng.uniform(.72, 1.08)
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr * .78))
    c.poly(pts, color, (22, 27, 27), 2)
    c.poly([(x - r * .45, y - r * .25), (x - r * .05, y - r * .60),
            (x + r * .38, y - r * .28), (x + r * .08, y + r * .02)],
           shade(color, 1.42))


def plate(c: Canvas, cx, cy, w, h, metal=(119, 140, 145)):
    # Isometric iron plate with visible thickness.
    c.poly([(cx - w / 2, cy), (cx + w * .12, cy - h / 2), (cx + w / 2, cy - h * .08),
            (cx + w * .25, cy + h * .42), (cx - w * .34, cy + h * .30)],
           metal, (28, 37, 40), 2)
    c.poly([(cx - w * .34, cy + h * .30), (cx + w * .25, cy + h * .42),
            (cx + w * .25, cy + h * .58), (cx - w * .34, cy + h * .46)],
           shade(metal, .55), (28, 37, 40), 1.6)
    c.poly([(cx + w * .25, cy + h * .42), (cx + w / 2, cy - h * .08),
            (cx + w / 2, cy + h * .08), (cx + w * .25, cy + h * .58)],
           shade(metal, .72), (28, 37, 40), 1.6)
    c.line([(cx - w * .30, cy - .5), (cx + w * .10, cy - h * .36),
            (cx + w * .36, cy - h * .08)], shade(metal, 1.48), 2)
    c.line([(cx - w * .18, cy + h * .12), (cx + w * .18, cy + h * .20)],
           shade(metal, .82), 1.2)


def recipe_icon(molten: bool):
    c = Canvas(128, 128, 4)
    # Ingredient cluster: coal and iron ore.
    rock(c, 27, 29, 15, (43, 48, 48), 11)
    rock(c, 43, 20, 9, (57, 61, 59), 12)
    rock(c, 42, 39, 9, (31, 35, 36), 13)
    rock(c, 82, 27, 13, (130, 94, 64), 14)
    rock(c, 98, 38, 10, (151, 111, 76), 15)
    rock(c, 72, 42, 8, (111, 81, 58), 16)
    c.line([(56, 34), (68, 34)], (184, 181, 158, 170), 3)
    if not molten:
        plate(c, 61, 88, 70, 31, (91, 113, 120))
        plate(c, 69, 76, 66, 28, (111, 134, 141))
        plate(c, 62, 64, 61, 25, (130, 151, 155))
    else:
        # Glowing blue-white molten iron, as in Space Age's fluid palette.
        c.poly([(29, 65), (98, 65), (89, 107), (39, 107)],
               (61, 77, 82), (23, 31, 33), 2.5)
        c.poly([(73, 68), (96, 68), (89, 104), (76, 104)], shade((61, 77, 82), .53))
        c.ellipse((26, 56, 101, 76), (24, 33, 37), (133, 148, 148), 2.5)
        c.ellipse((34, 60, 93, 72), (15, 82, 133), (35, 167, 220), 1.5)
        c.arc((38, 60, 89, 72), 8, 172, (151, 239, 255), 2.5)
        c.poly([(69, 69), (82, 69), (77, 88), (71, 91)], (34, 150, 215), None)
        c.poly([(73, 70), (78, 70), (75, 84), (72, 86)], (166, 241, 255), None)
        c.ellipse((66, 89, 82, 108), (33, 143, 207, 230))
        c.ellipse((70, 92, 77, 101), (143, 231, 255, 230))
    c.finish().save(ICONS / ("recipe-molten-iron.png" if molten else "recipe-iron-plates.png"), optimize=True)


def main():
    # Entity sprites are rendered by render_graphics.py and assembled by
    # assemble_renders.py. This legacy 2D generator now owns the two recipe
    # icons only, so it cannot overwrite the 3D entity artwork by accident.
    recipe_icon(False)
    recipe_icon(True)
    print("Recipe icons generated. Use render_graphics.py + assemble_renders.py for entity art.")


if __name__ == "__main__":
    main()
