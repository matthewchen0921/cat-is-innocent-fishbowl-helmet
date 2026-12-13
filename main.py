#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A prim orange tabby sits bolt upright, paws neatly together, eyes sliding
sideways in perfect innocence -- while wearing the goldfish bowl as a
helmet. The goldfish, still swimming inside it, stares straight at the
viewer. One clue, no caption: the bowl is the whole alibi, and it fails.

Pure standard library: the picture is rasterised from flat shapes at 2x
and box-downsampled to a 1024x1024 PNG written to /output/entry.png
(or ./entry.png when /output is not writable).
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
OUT_W = OUT_H = 1024

INK = (74, 44, 36)         # warm dark brown outline
CREAM = (255, 243, 214)
WALL_DOT = (250, 225, 175)
FLOOR = (38, 122, 120)
RUG = (238, 108, 92)
RUG_IN = (246, 141, 116)
ORANGE = (245, 154, 62)
ORANGE_D = (219, 112, 38)
BELLY = (255, 231, 196)
PINK = (244, 141, 151)
BLUSH = (250, 170, 150)
WATER = (86, 178, 224)
WATER_D = (46, 132, 196)
GLASS = (23, 96, 110)
FISH = (255, 190, 44)
FISH_D = (240, 138, 30)
LEAF = (52, 168, 104)
WHITE = (255, 255, 255)
BLACK = (38, 30, 34)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _set(self, x, y, color, alpha):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            if alpha >= 1.0:
                self.px[i:i + 3] = bytes(color)
            else:
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - alpha)
                                         + color[k] * alpha)

    def span(self, y, x0, x1, color, alpha=1.0):
        y = int(round(y))
        if not (0 <= y < H):
            return
        x0 = max(0, int(round(x0)))
        x1 = min(W - 1, int(round(x1)))
        if x1 < x0:
            return
        if alpha >= 1.0:
            row = bytes(color) * (x1 - x0 + 1)
            i = (y * W + x0) * 3
            self.px[i:i + len(row)] = row
        else:
            for x in range(x0, x1 + 1):
                self._set(x, y, color, alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(int(y0 * S), int(y1 * S)):
            self.span(y, x0 * S, x1 * S, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            t = (yy / S - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(yy, (cx - dx) * S, (cx + dx) * S, color, alpha)

    def ellipse_ring(self, cx, cy, rx, ry, thick, color, alpha=1.0):
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            t = (yy / S - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            irx, iry = rx - thick, ry - thick
            ti = (yy / S - cy) / iry
            if abs(ti) >= 1:
                self.span(yy, (cx - dx) * S, (cx + dx) * S, color, alpha)
            else:
                dxi = irx * math.sqrt(1 - ti * ti)
                self.span(yy, (cx - dx) * S, (cx - dxi) * S, color, alpha)
                self.span(yy, (cx + dxi) * S, (cx + dx) * S, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
            y = yy / S
            xs = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i] * S, xs[i + 1] * S, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def line(self, x0, y0, x1, y1, thick, color, alpha=1.0):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist * S))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        thick / 2, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, thick, color, alpha=1.0):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) * S / 4))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + rx * math.cos(a), cy + ry * math.sin(a),
                        thick / 2, color, alpha)

    def outlined_ellipse(self, cx, cy, rx, ry, color, thick=7):
        self.ellipse(cx, cy, rx + thick, ry + thick, INK)
        self.ellipse(cx, cy, rx, ry, color)


def draw(c):
    # --- room -------------------------------------------------------------
    c.rect(0, 0, 1024, 1024, CREAM)
    for gy in range(70, 740, 92):                    # faint wallpaper dots
        for gx in range(60 + (gy // 92 % 2) * 46, 1024, 92):
            c.circle(gx, gy, 7, WALL_DOT)
    c.rect(0, 768, 1024, 1024, FLOOR)
    c.rect(0, 756, 1024, 772, INK)
    c.ellipse(512, 892, 438, 112, INK)
    c.ellipse(512, 888, 430, 106, RUG)
    c.ellipse(512, 888, 338, 78, RUG_IN)
    c.ellipse(512, 888, 338, 78, RUG_IN)
    # a small puddle the bowl has already dripped on the rug
    c.ellipse(232, 918, 86, 20, WATER_D)
    c.ellipse(232, 914, 76, 16, WATER)
    c.ellipse(806, 932, 58, 14, WATER_D)
    c.ellipse(806, 929, 50, 11, WATER)

    # --- tail, curled round the side like nothing happened ----------------
    c.arc(716, 796, 162, 110, -1.25, 1.55, 62, INK)
    c.arc(716, 796, 162, 110, -1.25, 1.55, 48, ORANGE)
    for a in (-0.55, 0.05, 0.65, 1.2):               # tail stripes
        x = 716 + 162 * math.cos(a)
        y = 796 + 110 * math.sin(a)
        c.line(x - 4, y - 22, x + 4, y + 22, 13, ORANGE_D)

    # --- body: bolt upright, paws together, a statue of innocence ---------
    c.outlined_ellipse(300, 812, 108, 118, ORANGE)   # haunches
    c.outlined_ellipse(724, 812, 108, 118, ORANGE)
    c.outlined_ellipse(512, 706, 252, 238, ORANGE, thick=8)
    for sx, sy in ((322, 640), (306, 716), (702, 640), (718, 716)):
        c.line(sx - 26, sy, sx + 26, sy + 10, 15, ORANGE_D)   # flank stripes
    c.ellipse(512, 742, 148, 182, BELLY)
    for lx in (462, 562):                            # front legs
        c.ellipse(lx, 668, 34, 34, INK)
        c.rect(lx - 34, 668, lx + 34, 884, INK)
        c.ellipse(lx, 668, 27, 27, ORANGE)
        c.rect(lx - 27, 668, lx + 27, 884, ORANGE)
        c.ellipse(lx, 892, 46, 30, INK)
        c.ellipse(lx, 888, 40, 25, ORANGE)
        for tx in (-16, 0, 16):                      # toe lines
            c.line(lx + tx, 874, lx + tx, 892, 5, INK)

    # --- ears, flattened out sideways by the bowl sitting on them ----------
    for pts, inner in (
            ([(366, 352), (262, 252), (452, 272)], [(368, 326), (306, 272), (428, 282)]),
            ([(658, 352), (762, 252), (572, 272)], [(656, 326), (718, 272), (596, 282)])):
        cx = sum(p[0] for p in pts) / 3
        cy = sum(p[1] for p in pts) / 3
        big = [(cx + (x - cx) * 1.09, cy + (y - cy) * 1.09) for x, y in pts]
        c.polygon(big, INK)
        c.polygon(pts, ORANGE)
        c.polygon(inner, PINK)

    # --- head --------------------------------------------------------------
    c.outlined_ellipse(512, 446, 196, 182, ORANGE, thick=8)
    c.ellipse(512, 540, 118, 82, BELLY)              # muzzle / chin patch
    c.ellipse(376, 520, 42, 26, BLUSH, alpha=0.75)   # blush: butter wouldn't melt
    c.ellipse(648, 520, 42, 26, BLUSH, alpha=0.75)
    for sx in (352, 672):                            # cheek stripes
        c.line(sx - 18, 452, sx + 18, 460, 13, ORANGE_D)
        c.line(sx - 16, 494, sx + 16, 500, 13, ORANGE_D)

    # eyes sliding hard sideways, away from the evidence
    for ex in (436, 588):
        c.ellipse(ex, 452, 41, 47, INK)
        c.ellipse(ex, 452, 35, 41, WHITE)
        c.circle(ex - 18, 446, 17, BLACK)            # pupils: hard to the left
        c.circle(ex - 23, 439, 6, WHITE)
        c.arc(ex, 402, 40, 22, math.pi * 1.15, math.pi * 1.85, 9, INK)  # raised brows
    # nose and a tiny, tight, totally-normal mouth
    c.polygon([(492, 512), (532, 512), (512, 536)], INK)
    c.polygon([(497, 515), (527, 515), (512, 532)], PINK)
    c.arc(490, 540, 24, 16, 0.15, math.pi * 0.95, 7, INK)
    c.arc(534, 540, 24, 16, 0.05, math.pi * 0.85, 7, INK)
    for side in (-1, 1):                             # whiskers, perfectly still
        for dy, tilt in ((-16, -14), (4, 0), (24, 14)):
            c.line(512 + side * 66, 522 + dy,
                   512 + side * 196, 522 + dy + tilt, 6, INK)

    # --- THE EVIDENCE: the goldfish bowl, worn as a helmet -----------------
    bx, by, br = 512, 196, 172
    # water, clipped to the bowl, flat surface with a bright rim line
    for yy in range(int((by - br) * S), int((by + br) * S) + 1):
        y = yy / S
        t = (y - by) / br
        if abs(t) > 1:
            continue
        dx = (br - 8) * math.sqrt(1 - t * t)
        if y >= 132:
            c.span(yy, (bx - dx) * S, (bx + dx) * S, WATER, alpha=0.62)
    c.line(bx - 138, 132, bx + 138, 132, 7, WHITE, alpha=0.8)
    # plant at the bottom of the bowl
    for px, sway in ((442, -20), (466, 14), (488, -8)):
        for i in range(26):
            t = i / 25
            c.circle(px + sway * math.sin(t * 2.6), 346 - 108 * t,
                     9 - 4 * t, LEAF)
    # the goldfish: alive, well, and looking straight at the viewer
    fx, fy = 548, 222
    c.polygon([(fx + 58, fy), (fx + 112, fy - 46), (fx + 104, fy),
               (fx + 112, fy + 46)], FISH_D)         # tail
    c.ellipse(fx, fy, 82, 52, INK)
    c.ellipse(fx, fy, 76, 46, FISH)
    c.arc(fx - 34, fy, 30, 42, -1.15, 1.15, 7, FISH_D)       # gill
    c.polygon([(fx + 2, fy + 26), (fx + 44, fy + 58), (fx + 52, fy + 18)],
              FISH_D)                                # fin
    c.circle(fx - 46, fy - 12, 15, WHITE)
    c.circle(fx - 50, fy - 8, 8, BLACK)              # eye, aimed down at the cat
    c.circle(fx - 53, fy - 11, 3, WHITE)
    c.ellipse_ring(fx - 72, fy + 14, 10, 12, 5, FISH_D)      # 'o' mouth
    for bxx, byy, brr in ((482, 164, 11), (506, 142, 8), (460, 192, 7)):
        c.ellipse_ring(bxx, byy, brr, brr, 4, WHITE, alpha=0.9)   # bubbles
    # glass rim and shine
    c.ellipse_ring(bx, by, br, br, 11, GLASS)
    c.arc(bx, by, br - 30, br - 30, math.pi * 1.08, math.pi * 1.42,
          15, WHITE, alpha=0.85)
    c.arc(bx, by, br - 30, br - 30, math.pi * 0.12, math.pi * 0.3,
          11, WHITE, alpha=0.55)
    # drips escaping down the cat's forehead
    for dx, dy in ((368, 322), (656, 322), (512, 402)):
        c.polygon([(dx, dy - 26), (dx - 13, dy + 8), (dx + 13, dy + 8)],
                  WATER_D)
        c.circle(dx, dy + 10, 13, WATER_D)
        c.circle(dx - 4, dy + 4, 4, WHITE)
    return c


def png_bytes(c):
    raw = bytearray()
    for y in range(OUT_H):
        raw.append(0)
        for x in range(OUT_W):
            for k in range(3):
                total = 0
                for dy in range(S):
                    base = ((y * S + dy) * W + x * S) * 3 + k
                    for dx in range(S):
                        total += c.px[base + dx * 3]
                raw.append(total // (S * S))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", OUT_W, OUT_H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    data = png_bytes(draw(Canvas()))
    for path in ("/output/entry.png", "entry.png"):
        try:
            folder = os.path.dirname(path)
            if folder:
                os.makedirs(folder, exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(data)
            print("wrote", path, len(data), "bytes")
            return
        except OSError:
            continue
    raise SystemExit("could not write entry.png anywhere")


if __name__ == "__main__":
    main()
