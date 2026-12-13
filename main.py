#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A single-frame visual gag drawn by a deterministic, stdlib-only
program: an orange cat sits perfectly prim, paws together, wide
innocent eyes gazing away -- beside a toppled Christmas tree, with
the tree's gold star perched crookedly on its ear.

No network, no random, no clock, no model call, no Pillow: a small
scanline rasteriser renders at 2x and box-downscales, and a zlib
PNG writer emits the result. Writes /output/entry.png by default;
an optional argv[1] (or $MAKEFUN_OUTPUT_DIR) redirects it for local
testing only.
"""
import math
import os
import struct
import sys
import zlib

SIZE = 1024
SS = 2
W = SIZE * SS
H = SIZE * SS


class Canvas:
    """RGB framebuffer with scanline-span shape fills (1024-space)."""

    def __init__(self, colour):
        self.px = bytearray(bytes(colour) * (W * H))

    def _span(self, y, x0, x1, colour):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        row = y * W * 3
        self.px[row + x0 * 3: row + (x1 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, colour):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, x * SS, (x + w) * SS - 1, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = ((yy / SS) - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._span(yy, (cx - dx) * SS, (cx + dx) * SS - 1, colour)

    def circle(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def polygon(self, points, colour):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, nodes[i], nodes[i + 1] - 1, colour)

    def line(self, x1, y1, x2, y2, width, colour):
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], colour)
        self.circle(x1, y1, width / 2, colour)
        self.circle(x2, y2, width / 2, colour)

    def arc(self, cx, cy, rx, ry, a0, a1, width, colour):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], width, colour)
            prev = p

    def star(self, cx, cy, r, rot, colour):
        pts = []
        for i in range(10):
            rad = r if i % 2 == 0 else r * 0.45
            a = rot + i * math.pi / 5
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
        self.polygon(pts, colour)


def downscale(canvas):
    """Box-downscale the 2x framebuffer to SIZE x SIZE RGB rows."""
    src = canvas.px
    rows = []
    for y in range(SIZE):
        row = bytearray(SIZE * 3)
        base0 = (2 * y) * W * 3
        base1 = (2 * y + 1) * W * 3
        for x in range(SIZE):
            o = x * 3
            s = x * 6
            for c in range(3):
                row[o + c] = (src[base0 + s + c] + src[base0 + s + 3 + c]
                              + src[base1 + s + c] + src[base1 + s + 3 + c]) // 4
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + r for r in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


WALL = (247, 231, 199)
WALL_DOT = (238, 216, 178)
GLOW = (255, 243, 214)
FLOOR = (166, 106, 62)
FLOOR_DARK = (146, 90, 50)
RUG = (128, 42, 52)
RUG_RING = (168, 74, 74)
SHADOW = (110, 66, 44)
GREEN_D = (20, 84, 44)
GREEN = (30, 116, 62)
GREEN_L = (44, 146, 78)
TRUNK = (110, 68, 38)
POT = (178, 52, 44)
POT_D = (140, 36, 34)
GOLD = (244, 183, 49)
GOLD_D = (196, 132, 26)
RED = (214, 48, 49)
BLUE = (52, 110, 190)
PINK_BAUBLE = (238, 130, 170)
FUR = (238, 145, 52)
FUR_D = (205, 108, 34)
CREAM = (255, 244, 224)
PINK = (244, 150, 160)
INK = (52, 36, 30)
WHITE = (255, 255, 255)
IRIS = (58, 148, 96)


def bauble(c, x, y, r, colour):
    c.circle(x, y, r, colour)
    c.circle(x - r * 0.35, y - r * 0.35, r * 0.28, WHITE)


def fallen_tree(c):
    """Pine tree toppled on its side: pot at right, tip pointing at the cat."""
    base = (888, 748)
    tip = (452, 662)
    ax, ay = tip[0] - base[0], tip[1] - base[1]
    length = math.hypot(ax, ay)
    ux, uy = ax / length, ay / length
    nx, ny = -uy, ux  # perpendicular

    def at(t, off):
        return (base[0] + ax * t + nx * off, base[1] + ay * t + ny * off)

    # one filled cone silhouette, banded into tiers along its axis:
    # widest at the pot, narrowing to the tip by the cat
    bands = [(0.00, 0.30, 188, 146, GREEN_D), (0.24, 0.52, 152, 114, GREEN),
             (0.46, 0.72, 120, 84, GREEN_D), (0.66, 0.88, 90, 52, GREEN),
             (0.82, 1.02, 58, 4, GREEN_L)]
    for t0, t1, w0, w1, colour in bands:
        skirt = [at(t0, -w0), at(t1, -w1), at(t1, w1), at(t0, w0),
                 at(t0 - 0.045, w0 * 0.55), at(t0 - 0.02, 0),
                 at(t0 - 0.045, -w0 * 0.55)]
        cx = sum(p[0] for p in skirt) / len(skirt)
        cy = sum(p[1] for p in skirt) / len(skirt)
        c.polygon([(cx + (x - cx) * 1.04, cy + (y - cy) * 1.04) for x, y in skirt],
                  (13, 58, 32))
        c.polygon(skirt, colour)

    # tipped pot + trunk gripping the base end
    c.polygon([at(-0.16, -58), at(0.01, -74), at(0.01, 74), at(-0.16, 58)], POT_D)
    c.polygon([at(-0.145, -49), at(-0.005, -63), at(-0.005, 63),
               at(-0.145, 49)], POT)
    c.polygon([at(-0.02, -19), at(0.10, -19), at(0.10, 19), at(-0.02, 19)], TRUNK)

    # gold tinsel zig-zagging across the cone
    zig = [at(0.10, -150), at(0.22, 128), at(0.36, -116), at(0.48, 94),
           at(0.60, -86), at(0.70, 64), at(0.80, -54), at(0.90, 28)]
    for (x1, y1), (x2, y2) in zip(zig, zig[1:]):
        c.line(x1, y1, x2, y2, 11, GOLD)

    # baubles still hanging on, plus a few that rolled away
    for t, off, r, colour in [(0.14, -88, 27, RED), (0.22, 70, 24, BLUE),
                              (0.36, -64, 26, GOLD), (0.44, 52, 23, PINK_BAUBLE),
                              (0.58, -44, 24, RED), (0.66, 36, 21, BLUE),
                              (0.78, -26, 20, GOLD), (0.88, 12, 17, RED)]:
        x, y = at(t, off)
        bauble(c, x, y, r, colour)
    bauble(c, 612, 942, 25, BLUE)
    bauble(c, 548, 896, 20, GOLD)


def cat(c):
    """Prim, upright, blameless: paws together, gaze averted, tail neat."""
    # tail curled tidily around the right side, striped tip
    c.arc(300, 792, 196, 96, math.radians(-38), math.radians(88), 52, FUR_D)
    c.arc(300, 792, 196, 96, math.radians(52), math.radians(88), 52, CREAM)
    # haunches and upright body
    c.ellipse(300, 756, 182, 152, FUR)
    c.ellipse(300, 606, 146, 196, FUR)
    c.ellipse(300, 646, 70, 136, CREAM)          # white chest bib
    for sx in (-1, 1):                            # side stripes
        for i, yy in enumerate((560, 624, 688)):
            c.line(300 + sx * 104, yy, 300 + sx * 140, yy + 18, 15, FUR_D)
    # front legs pressed together, paws side by side
    for lx in (262, 338):
        c.ellipse(lx, 788, 36, 92, FUR_D)
        c.ellipse(lx, 786, 30, 88, FUR)
        c.ellipse(lx, 878, 52, 30, FUR_D)
        c.ellipse(lx, 876, 48, 27, CREAM)
        c.line(lx - 16, 858, lx - 16, 884, 6, FUR_D)
        c.line(lx + 16, 858, lx + 16, 884, 6, FUR_D)
    # ears, then head
    c.polygon([(196, 332), (206, 188), (300, 262)], FUR)
    c.polygon([(404, 332), (394, 188), (300, 262)], FUR)
    c.polygon([(216, 306), (222, 222), (272, 266)], PINK)
    c.polygon([(384, 306), (378, 222), (328, 266)], PINK)
    c.circle(300, 368, 140, FUR)
    c.ellipse(300, 428, 88, 62, CREAM)           # muzzle
    for dx in (-46, 0, 46):                       # forehead stripes
        c.line(300 + dx, 244, 300 + dx, 282, 14, FUR_D)
    # wide innocent eyes, pupils slid up and away from the tree
    for ex in (240, 360):
        c.ellipse(ex, 362, 40, 48, WHITE)
        c.circle(ex - 13, 344, 27, IRIS)
        c.circle(ex - 15, 342, 15, INK)
        c.circle(ex - 22, 332, 8, WHITE)
        c.arc(ex, 306, 34, 20, math.radians(215), math.radians(325), 8, FUR_D)
    c.ellipse(196, 432, 30, 17, PINK)             # blush
    c.ellipse(404, 432, 30, 17, PINK)
    c.polygon([(284, 410), (316, 410), (300, 430)], (226, 96, 110))  # nose
    c.arc(284, 430, 17, 13, math.radians(15), math.radians(165), 7, INK)
    c.arc(316, 430, 17, 13, math.radians(15), math.radians(165), 7, INK)
    for sx in (-1, 1):                            # whiskers
        for dy, tilt in ((-12, -16), (4, 0), (20, 16)):
            c.line(300 + sx * 62, 424 + dy, 300 + sx * 168, 424 + dy + tilt, 5, INK)
    # the tree's star, perched crookedly on the right ear
    c.star(430, 222, 62, math.radians(-68), GOLD_D)
    c.star(430, 222, 54, math.radians(-68), GOLD)
    c.circle(430, 222, 13, GOLD_D)


def draw():
    c = Canvas(WALL)
    for gx in range(64, SIZE, 128):               # faint wallpaper dots
        for gy in range(64, 720, 128):
            c.circle(gx, gy, 7, WALL_DOT)
    c.circle(300, 452, 292, GLOW)                 # innocent spotlight
    # festive garland swag on the wall (background, not the clue)
    c.arc(772, -118, 252, 252, math.radians(38), math.radians(142), 30, GREEN_D)
    c.arc(772, -118, 252, 252, math.radians(38), math.radians(142), 18, GREEN)
    for ang, colour in ((52, RED), (72, GOLD), (90, BLUE), (108, PINK_BAUBLE),
                        (128, RED)):
        a = math.radians(ang)
        bauble(c, 772 + 252 * math.cos(a), -118 + 252 * math.sin(a), 19, colour)
    c.rect(0, 748, SIZE, SIZE - 748, FLOOR)
    for i in range(4):
        c.rect(0, 748 + i * 70, SIZE, 6, FLOOR_DARK)
    c.rect(0, 736, SIZE, 14, (255, 250, 238))     # skirting board
    c.ellipse(512, 876, 486, 128, RUG)
    c.ellipse(512, 876, 428, 100, RUG_RING)
    c.ellipse(512, 876, 372, 76, RUG)
    c.ellipse(700, 868, 320, 56, (112, 38, 46))   # tree shadow on rug
    c.ellipse(300, 892, 204, 42, (112, 38, 46))   # cat shadow
    fallen_tree(c)
    cat(c)
    return c


def main():
    out = "/output/entry.png"
    if len(sys.argv) > 1:
        out = sys.argv[1]
    elif os.environ.get("MAKEFUN_OUTPUT_DIR"):
        out = os.path.join(os.environ["MAKEFUN_OUTPUT_DIR"], "entry.png")
    write_png(out, downscale(draw()))


if __name__ == "__main__":
    main()
