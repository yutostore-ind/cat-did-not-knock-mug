#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

One square 1024x1024 PNG drawn with the Python standard library only
(the grader's pinned python3.13 image has no third-party packages, so
this file rasterises flat shapes itself and encodes the PNG with
zlib/struct, supersampled 2x and box-downscaled for clean edges).

Scene: an orange house cat sits bolt upright on a wooden table beside
a freshly tipped-over red mug. Coffee pools under the mug and a trail
of brown pawprints curves across the table straight to the cat's feet.
The cat stares at the viewer with huge blameless eyes, one front paw
raised in a "who, me?" wave -- still dripping coffee, with one drop
on its chin. No caption: the pawprints solve the crime.
"""

import binascii
import math
import os
import struct
import zlib

S = 2  # supersample factor
SIZE = 1024
W = H = SIZE * S

WALL = (32, 110, 122)
WALL_LIGHT = (52, 138, 148)
WINDOW = (214, 242, 240)
WINDOW_FRAME = (240, 234, 214)
TABLE = (196, 138, 88)
TABLE_DARK = (156, 104, 62)
TABLE_LINE = (172, 118, 72)
SHADOW = (150, 100, 60)
MUG_RED = (228, 56, 60)
MUG_DARK = (164, 34, 40)
MUG_RIM = (246, 238, 226)
COFFEE = (96, 52, 24)
COFFEE_LIGHT = (150, 96, 50)
FUR = (252, 158, 52)
FUR_DARK = (208, 108, 30)
FUR_STRIPE = (196, 96, 26)
CREAM = (255, 246, 228)
PINK = (246, 170, 186)
NOSE = (232, 110, 138)
WHITE = (255, 255, 255)
BLACK = (30, 24, 22)
EYE_GREEN = (64, 140, 92)


class Canvas:
    """RGB raster at supersampled resolution; coordinates in 1024-space."""

    def __init__(self, color):
        self.rows = [bytearray(bytes(color) * W) for _ in range(H)]

    def span(self, y, x0, x1, color):
        a = max(0, int(round(x0 * S)))
        b = min(W, int(round(x1 * S)))
        if b <= a:
            return
        seg = bytes(color) * (b - a)
        for yy in range(int(round(y * S)), int(round((y + 1) * S))):
            if 0 <= yy < H:
                self.rows[yy][a * 3:b * 3] = seg

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0), int(y1)):
            self.span(y, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(yy, cx - dx, cx + dx, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(yy, nodes[i], nodes[i + 1], color)

    def thick_line(self, x0, y0, x1, y1, r, color):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(1.0, r * 0.4)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)

    def curve(self, pts, r, color):
        for i in range(len(pts) - 1):
            self.thick_line(pts[i][0], pts[i][1], pts[i + 1][0],
                            pts[i + 1][1], r, color)

    def arc(self, cx, cy, rx, ry, a0, a1, r, color):
        steps = 40
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], r, color)
            prev = p


def pawprint(cv, cx, cy, scale, color):
    cv.ellipse(cx, cy, 17 * scale, 13 * scale, color)
    for dx, dy in ((-19, -14), (-7, -20), (6, -20), (18, -13)):
        cv.ellipse(cx + dx * scale, cy + dy * scale,
                   6.5 * scale, 8.5 * scale, color)


def draw():
    cv = Canvas(WALL)
    # Wall with a soft light patch and a window, upper left.
    cv.rect(0, 0, 1024, 700, WALL)
    cv.ellipse(240, 230, 330, 260, WALL_LIGHT)
    cv.rect(70, 70, 360, 420, WINDOW_FRAME)
    cv.rect(92, 92, 338, 398, WINDOW)
    cv.rect(205, 92, 225, 398, WINDOW_FRAME)
    cv.rect(92, 232, 338, 252, WINDOW_FRAME)
    cv.circle(280, 160, 34, (252, 214, 110))  # morning sun
    # Wooden table.
    cv.rect(0, 690, 1024, 1024, TABLE)
    cv.rect(0, 690, 1024, 706, TABLE_LINE)
    for y in (790, 890, 975):
        cv.rect(0, y, 1024, y + 5, TABLE_LINE)
    cv.rect(0, 985, 1024, 1024, TABLE_DARK)

    # Shadows.
    cv.ellipse(330, 872, 215, 34, SHADOW)
    cv.ellipse(735, 962, 230, 36, SHADOW)

    # Coffee spill pooling from the tipped mug toward the cat.
    cv.ellipse(415, 862, 185, 42, COFFEE)
    cv.ellipse(505, 880, 120, 30, COFFEE)
    cv.ellipse(360, 850, 90, 20, COFFEE_LIGHT)
    for x, y, r in ((215, 905, 10), (255, 925, 7), (600, 845, 8),
                    (640, 905, 6), (185, 845, 7)):
        cv.circle(x, y, r, COFFEE)

    # Tipped-over red mug, mouth facing right and slightly toward viewer.
    # Handle first (behind body): a fat ring arc on the upper-left side.
    cv.arc(268, 742, 62, 58, math.radians(95), math.radians(330), 17, MUG_DARK)
    # Body: rotated slab from base (left) to mouth (right).
    cv.polygon([(238, 700), (428, 742), (408, 852), (222, 812)], MUG_RED)
    cv.polygon([(238, 700), (428, 742), (420, 782), (232, 742)], MUG_DARK)
    # Base disc at the left end.
    cv.ellipse(232, 756, 26, 58, MUG_DARK)
    cv.ellipse(232, 756, 15, 42, MUG_RED)
    # Mouth: cream rim ellipse with dark coffee inside, tilted.
    cv.ellipse(420, 797, 34, 58, MUG_RIM)
    cv.ellipse(422, 797, 24, 46, COFFEE)
    cv.ellipse(416, 772, 10, 18, COFFEE_LIGHT)
    # Last stream of coffee from mouth to puddle.
    cv.polygon([(428, 838), (446, 842), (470, 876), (438, 878)], COFFEE)

    # Pawprint trail: from the spill, curving to the cat's feet.

    # ---- The cat, sitting bolt upright, right of centre. ----
    # Tail curled around the left side, tip resting near the pawprints.
    cv.curve([(610, 920), (545, 945), (520, 895), (560, 855)], 30, FUR)
    cv.curve([(545, 945), (522, 900)], 30, FUR_STRIPE)
    cv.circle(560, 855, 30, CREAM)
    # Haunches and body.
    cv.ellipse(612, 880, 92, 95, FUR)
    cv.ellipse(852, 880, 92, 95, FUR)
    cv.ellipse(732, 770, 152, 195, FUR)
    cv.ellipse(732, 815, 98, 140, CREAM)  # belly
    # Body stripes.
    for x, y in ((612, 700), (606, 760), (856, 700), (862, 760)):
        cv.thick_line(x - 26, y, x + 26, y + 14, 9, FUR_STRIPE)
    # Planted front leg (viewer left) with a coffee-stained paw.
    cv.thick_line(672, 800, 660, 925, 34, FUR)
    cv.ellipse(658, 940, 46, 26, CREAM)
    cv.ellipse(640, 932, 20, 13, COFFEE_LIGHT)  # stained toes
    # Raised front paw (viewer right): the "who, me?" wave.
    cv.thick_line(805, 745, 892, 585, 38, FUR)
    cv.circle(905, 552, 62, FUR)
    cv.ellipse(905, 568, 36, 28, PINK)  # main pad
    for dx, dy in ((-40, -36), (-14, -50), (14, -50), (40, -36)):
        cv.ellipse(905 + dx, 552 + dy, 13, 16, PINK)  # toe beans
    cv.ellipse(874, 598, 20, 14, COFFEE)  # coffee on the raised paw
    # A drip falling from the raised paw.
    cv.polygon([(866, 614), (882, 614), (874, 646)], COFFEE)
    cv.circle(874, 658, 8, COFFEE)

    # Head.
    cv.polygon([(632, 372), (612, 238), (712, 312)], FUR)   # left ear
    cv.polygon([(832, 372), (852, 238), (752, 312)], FUR)   # right ear
    cv.polygon([(640, 348), (630, 272), (692, 318)], PINK)
    cv.polygon([(824, 348), (834, 272), (772, 318)], PINK)
    cv.circle(732, 440, 148, FUR)
    # Forehead stripes.
    for dx in (-46, 0, 46):
        cv.thick_line(732 + dx, 308, 732 + dx, 352, 9, FUR_STRIPE)
    # Cheek stripes.
    cv.thick_line(600, 470, 648, 482, 8, FUR_STRIPE)
    cv.thick_line(864, 470, 816, 482, 8, FUR_STRIPE)
    # Muzzle.
    cv.ellipse(732, 520, 86, 58, CREAM)
    cv.polygon([(712, 492), (752, 492), (732, 516)], NOSE)
    cv.arc(714, 512, 18, 14, math.radians(15), math.radians(160), 4, BLACK)
    cv.arc(750, 512, 18, 14, math.radians(20), math.radians(165), 4, BLACK)
    # One coffee drop on the chin.
    cv.circle(758, 562, 9, COFFEE)
    # Huge blameless eyes, pupils up and centred on the viewer.
    for ex in (668, 796):
        cv.ellipse(ex, 428, 42, 52, WHITE)
        cv.ellipse(ex, 434, 30, 40, EYE_GREEN)
        cv.ellipse(ex, 430, 15, 27, BLACK)
        cv.circle(ex - 10, 412, 9, WHITE)
        cv.circle(ex + 11, 450, 5, WHITE)
    # Raised innocent brows.
    cv.arc(668, 366, 44, 20, math.radians(195), math.radians(345), 6, FUR_DARK)
    cv.arc(796, 366, 44, 20, math.radians(195), math.radians(345), 6, FUR_DARK)
    # Whiskers.
    for dy, tilt in ((-16, -14), (2, 0), (20, 14)):
        cv.thick_line(656, 512 + dy, 540, 512 + dy + tilt, 3.5, WHITE)
        cv.thick_line(808, 512 + dy, 892, 512 + dy + tilt, 3.5, WHITE)
    # Pawprint trail in the foreground, drawn last so it stays readable:
    # from the spill, curving across the table to the cat's planted paw.
    pawprint(cv, 452, 938, 1.05, COFFEE)
    pawprint(cv, 548, 964, 1.0, COFFEE)
    pawprint(cv, 632, 952, 0.95, COFFEE)
    return cv


def encode_png(cv):
    # Box-downscale the supersampled raster to 1024x1024.
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)  # filter: none
        top = cv.rows[y * S]
        bot = cv.rows[y * S + 1]
        for x in range(SIZE):
            i = x * S * 3
            for c in range(3):
                raw.append((top[i + c] + top[i + 3 + c] +
                            bot[i + c] + bot[i + 3 + c]) // 4)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    png = encode_png(draw())
    if len(png) > 1024 * 1024:
        raise ValueError(f"entry.png must be at most 1 MiB, got {len(png)}")
    if not png.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("entry is not a PNG")
    output = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    os.makedirs(os.path.dirname(output) or ".", exist_ok=True)
    with open(output, "wb") as fh:
        fh.write(png)


if __name__ == "__main__":
    main()
