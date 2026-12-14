#!/usr/bin/env python3
"""Loaf Achieved: A Flour-Dusted Robot's First Sourdough.

One 1024x1024 picture: a tiny earnest kitchen robot, dusted head to
apron in flour, hoists a hilariously lopsided sourdough loaf on a
tilted board like a trophy.  Pure-stdlib rasterizer (shapes at 2x
supersampling, box-downsampled, PNG via zlib+struct).  Deterministic:
fixed seed, no time, no network, no external assets.
Honors MAKEFUN_OUTPUT_DIR (default /output/entry.png).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

# palette
CREAM = (252, 238, 214)
WALL_T = (250, 226, 190)
WALL_B = (238, 196, 152)
WOOD = (166, 106, 62)
WOOD_D = (128, 78, 44)
WOOD_L = (196, 138, 86)
TEAL = (64, 158, 160)
TEAL_D = (42, 116, 122)
TEAL_L = (120, 205, 200)
METAL = (214, 226, 228)
METAL_D = (150, 172, 178)
FACE = (38, 52, 66)
EYE = (255, 214, 110)
PINK = (248, 150, 140)
APRON = (250, 246, 236)
FLOUR = (255, 252, 244)
CRUST = (196, 118, 52)
CRUST_D = (150, 80, 34)
CRUST_L = (232, 168, 92)
SCORE = (250, 226, 178)
RED = (214, 72, 66)
INK = (74, 48, 36)


def _blend(x, y, rgb, a):
    if a >= 1.0:
        i = (y * SW + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = rgb
    elif a > 0.0:
        i = (y * SW + x) * 3
        buf[i] = int(buf[i] * (1 - a) + rgb[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + rgb[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + rgb[2] * a)


def _bbox(x0, y0, x1, y1):
    return (max(0, int(math.floor(x0 * SS))), max(0, int(math.floor(y0 * SS))),
            min(SW - 1, int(math.ceil(x1 * SS))), min(SH - 1, int(math.ceil(y1 * SS))))


def rect(x0, y0, x1, y1, rgb, a=1.0):
    ax, ay, bx, by = _bbox(x0, y0, x1, y1)
    if a >= 1.0:
        row = bytes(rgb) * (bx - ax + 1)
        for y in range(ay, by + 1):
            i = (y * SW + ax) * 3
            buf[i:i + len(row)] = row
    else:
        for y in range(ay, by + 1):
            for x in range(ax, bx + 1):
                _blend(x, y, rgb, a)


def vgrad(x0, y0, x1, y1, top, bot):
    ax, ay, bx, by = _bbox(x0, y0, x1, y1)
    for y in range(ay, by + 1):
        t = (y - ay) / max(1, by - ay)
        rgb = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        row = bytes(rgb) * (bx - ax + 1)
        i = (y * SW + ax) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, rgb, rot=0.0, a=1.0):
    r = max(rx, ry)
    ax, ay, bx, by = _bbox(cx - r, cy - r, cx + r, cy + r)
    c, s = math.cos(rot), math.sin(rot)
    for y in range(ay, by + 1):
        py = (y + 0.5) / SS - cy
        for x in range(ax, bx + 1):
            px = (x + 0.5) / SS - cx
            u = (px * c + py * s) / rx
            v = (-px * s + py * c) / ry
            if u * u + v * v <= 1.0:
                _blend(x, y, rgb, a)


def circle(cx, cy, r, rgb, a=1.0):
    ellipse(cx, cy, r, r, rgb, a=a)


def rrect(cx, cy, hw, hh, rad, rgb, rot=0.0, a=1.0):
    r = math.hypot(hw, hh)
    ax, ay, bx, by = _bbox(cx - r, cy - r, cx + r, cy + r)
    c, s = math.cos(rot), math.sin(rot)
    for y in range(ay, by + 1):
        py = (y + 0.5) / SS - cy
        for x in range(ax, bx + 1):
            px = (x + 0.5) / SS - cx
            u = abs(px * c + py * s) - (hw - rad)
            v = abs(-px * s + py * c) - (hh - rad)
            if math.hypot(max(u, 0.0), max(v, 0.0)) + min(max(u, v), 0.0) <= rad:
                _blend(x, y, rgb, a)


def capsule(x0, y0, x1, y1, rad, rgb, a=1.0):
    ax, ay, bx, by = _bbox(min(x0, x1) - rad, min(y0, y1) - rad,
                           max(x0, x1) + rad, max(y0, y1) + rad)
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1.0
    for y in range(ay, by + 1):
        py = (y + 0.5) / SS
        for x in range(ax, bx + 1):
            px = (x + 0.5) / SS
            t = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L2))
            if math.hypot(px - (x0 + t * dx), py - (y0 + t * dy)) <= rad:
                _blend(x, y, rgb, a)


def poly(pts, rgb, a=1.0):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    ax, ay, bx, by = _bbox(min(xs), min(ys), max(xs), max(ys))
    n = len(pts)
    for y in range(ay, by + 1):
        py = (y + 0.5) / SS
        for x in range(ax, bx + 1):
            px = (x + 0.5) / SS
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = pts[i]
                xj, yj = pts[j]
                if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                _blend(x, y, rgb, a)


def arc(cx, cy, rx, ry, thick, a0, a1, rgb, a=1.0):
    """Elliptical arc stroke, angles in radians (0 = +x, CCW in math,
    but y is flipped on screen so positive sweeps downward)."""
    r = max(rx, ry) + thick
    ax, ay, bx, by = _bbox(cx - r, cy - r, cx + r, cy + r)
    for y in range(ay, by + 1):
        py = (y + 0.5) / SS - cy
        for x in range(ax, bx + 1):
            px = (x + 0.5) / SS - cx
            d = math.hypot(px / rx, py / ry)
            if abs(d - 1.0) * min(rx, ry) <= thick:
                ang = math.atan2(py / ry, px / rx)
                if a0 <= ang <= a1:
                    _blend(x, y, rgb, a)


class Rng:
    def __init__(self, seed):
        self.s = seed

    def next(self):
        self.s = (self.s * 1103515245 + 12345) & 0x7FFFFFFF
        return self.s / 0x7FFFFFFF

    def rng(self, lo, hi):
        return lo + self.next() * (hi - lo)


def speckles(rng, cx, cy, rx, ry, n, rmax=5.0, a=0.9):
    for _ in range(n):
        ang = rng.next() * math.tau
        d = math.sqrt(rng.next())
        circle(cx + math.cos(ang) * rx * d, cy + math.sin(ang) * ry * d,
               rng.rng(1.5, rmax), FLOUR, a=a)


def sparkle(cx, cy, r, rgb=(255, 196, 80)):
    poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
          (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
          (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
          (cx - r * 0.22, cy - r * 0.22)], rgb)


# tiny 5x7 bitmap font, only the glyphs we need
FONT = {
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "s": ["00000", "00000", "01111", "10000", "01110", "00001", "11110"],
    "t": ["00100", "00100", "01110", "00100", "00100", "00101", "00010"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    " ": ["00000"] * 7,
}


def text(cx, cy, s, px, rgb):
    w = len(s) * 6 * px - px
    x = cx - w / 2
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    rect(x + gx * px, cy - 3.5 * px + gy * px,
                         x + (gx + 1) * px - 0.6, cy - 3.5 * px + (gy + 1) * px - 0.6, rgb)
        x += 6 * px


def draw():
    rng = Rng(20261214)
    # ---- warm kitchen wall + window light (left) ----
    vgrad(0, 0, W, 790, WALL_T, WALL_B)
    # window
    rrect(150, 235, 108, 150, 18, (255, 244, 205))
    rrect(150, 235, 108, 150, 18, WOOD_L, a=0.0)
    for (x0, y0, x1, y1) in [(42, 85, 258, 85), (42, 385, 258, 385),
                             (42, 85, 42, 385), (258, 85, 258, 385),
                             (150, 85, 150, 385), (42, 235, 258, 235)]:
        capsule(x0, y0, x1, y1, 7, WOOD)
    circle(105, 150, 34, (255, 214, 120))          # sun
    ellipse(195, 300, 42, 16, (255, 252, 240), a=0.85)  # cloud
    ellipse(90, 320, 34, 13, (255, 252, 240), a=0.8)
    # light rays slanting in
    poly([(258, 120), (760, 430), (760, 560), (258, 330)], (255, 240, 190), a=0.16)
    poly([(258, 360), (700, 640), (640, 700), (258, 470)], (255, 240, 190), a=0.12)
    # shelf with jars (right, quiet)
    rect(792, 300, 986, 316, WOOD)
    for (jx, jh, jc) in [(828, 74, (222, 160, 90)), (892, 96, (190, 210, 180)),
                         (950, 64, (236, 190, 150))]:
        rrect(jx, 300 - jh / 2, 24, jh / 2, 8, jc)
        rect(jx - 24, 300 - jh - 8, jx + 24, 300 - jh + 4, WOOD_D)
    # hanging utensils (right)
    capsule(862, 120, 862, 196, 5, METAL_D)
    ellipse(862, 222, 26, 30, METAL)
    ellipse(862, 222, 18, 22, METAL_D, a=0.55)
    capsule(930, 120, 930, 190, 5, METAL_D)
    for dx in (-14, 0, 14):
        capsule(930, 190, 930 + dx, 238, 4, METAL_D)

    # ---- wooden counter ----
    vgrad(0, 780, W, H, WOOD_L, WOOD)
    rect(0, 780, W, 794, WOOD_D)
    for i, gy in enumerate(range(830, 1024, 46)):
        rect(0, gy, W, gy + 3, WOOD_D, a=0.35)
    for _ in range(26):  # grain
        gx, gy = rng.rng(0, W), rng.rng(800, 1010)
        capsule(gx, gy, gx + rng.rng(40, 130), gy, 2, WOOD_D, a=0.22)
    ellipse(512, 952, 300, 42, (90, 52, 30), a=0.30)   # robot shadow

    # flour sack, tipped over (right) + spill
    ellipse(852, 918, 128, 40, FLOUR, a=0.95)
    speckles(rng, 852, 912, 150, 38, 40, 4)
    rrect(880, 828, 74, 92, 26, (232, 214, 182), rot=0.22)
    rrect(880, 828, 74, 92, 26, (0, 0, 0), a=0.0)
    ellipse(858, 752, 58, 26, (246, 238, 220), rot=0.22)   # sack mouth
    ellipse(858, 752, 42, 17, FLOUR, rot=0.22)
    text(876, 838, "FLOUR", 4.6, (168, 116, 70))
    speckles(rng, 880, 830, 66, 84, 46, 5)
    # mixing bowl (left)
    ellipse(150, 918, 104, 30, (70, 52, 40), a=0.25)
    poly([(58, 842), (242, 842), (214, 922), (86, 922)], (206, 92, 80))
    ellipse(150, 842, 92, 20, (232, 130, 112))
    ellipse(150, 840, 76, 15, (250, 240, 222))       # dough
    capsule(196, 842, 262, 764, 9, WOOD_L)           # spoon
    ellipse(268, 756, 17, 24, WOOD_L, rot=-0.6)
    speckles(rng, 150, 880, 70, 34, 30, 4)

    # ================= ROBOT =================
    cx = 512
    # feet / legs
    rrect(cx - 82, 930, 56, 24, 20, TEAL_D)
    rrect(cx + 82, 930, 56, 24, 20, TEAL_D)
    rect(cx - 100, 884, cx - 64, 920, METAL_D)
    rect(cx + 64, 884, cx + 100, 920, METAL_D)
    # arms raised to the board (behind body, in front of wall)
    capsule(cx - 150, 700, cx - 262, 368, 34, TEAL)
    capsule(cx + 150, 700, cx + 272, 400, 34, TEAL)
    capsule(cx - 150, 700, cx - 262, 368, 34, TEAL_L, a=0.25)
    circle(cx - 262, 362, 38, METAL)                 # hands under board
    circle(cx + 272, 394, 38, METAL)
    # body
    rrect(cx, 742, 168, 158, 74, TEAL)
    ellipse(cx - 62, 668, 88, 66, TEAL_L, a=0.5)     # sheen
    # apron (flour-dusted)
    poly([(cx - 104, 640), (cx + 104, 640), (cx + 128, 884), (cx - 128, 884)], APRON)
    rect(cx - 104, 640, cx + 104, 664, (238, 228, 208))
    capsule(cx - 104, 648, cx - 168, 596, 9, APRON)  # straps
    capsule(cx + 104, 648, cx + 168, 596, 9, APRON)
    rrect(cx, 806, 62, 44, 12, (240, 232, 214))      # pocket
    speckles(rng, cx, 760, 104, 116, 90, 5.5)
    # flour handprint on apron
    ellipse(cx - 56, 716, 21, 24, (226, 214, 192), a=0.9)
    ellipse(cx - 58, 713, 21, 24, FLOUR, a=0.95)
    for dx, dy in [(-30, -34), (-12, -44), (8, -46), (26, -36), (36, -8)]:
        ellipse(cx - 58 + dx, 713 + dy, 8, 13, FLOUR, a=0.95)
    # "1st LOAF!" ribbon badge on apron
    poly([(cx + 66, 700), (cx + 92, 700), (cx + 84, 748), (cx + 74, 730),
          (cx + 64, 748)], RED)
    circle(cx + 79, 684, 34, RED)
    circle(cx + 79, 684, 27, (255, 206, 84))
    text(cx + 79, 684, "1st", 3.4, INK)

    # neck + head
    rect(cx - 34, 592, cx + 34, 640, METAL_D)
    circle(cx - 196, 486, 34, TEAL)                  # ear knobs
    circle(cx + 196, 486, 34, TEAL)
    circle(cx - 196, 486, 17, EYE)
    circle(cx + 196, 486, 17, EYE)
    rrect(cx, 486, 196, 142, 92, METAL)
    ellipse(cx - 84, 404, 104, 52, (255, 255, 255), a=0.55)
    # face screen
    rrect(cx, 496, 158, 106, 66, FACE)
    # eyes: left glowing round, right squinting with pride
    circle(cx - 68, 478, 30, EYE, a=0.35)            # glow
    circle(cx - 68, 478, 19, EYE)
    circle(cx - 74, 471, 6, (255, 255, 255))
    arc(cx + 68, 490, 32, 24, 9, -math.pi * 0.92, -math.pi * 0.08, EYE)  # happy squint
    # rosy cheeks + proud open smile
    ellipse(cx - 108, 528, 26, 15, PINK, a=0.85)
    ellipse(cx + 108, 528, 26, 15, PINK, a=0.85)
    arc(cx, 512, 44, 36, 9, math.pi * 0.12, math.pi * 0.88, EYE)
    ellipse(cx, 542, 20, 12, (255, 150, 130))        # tongue hint
    # flour splat across face + head
    speckles(rng, cx + 30, 424, 130, 34, 18, 4)
    ellipse(cx + 126, 416, 36, 20, FLOUR, a=0.9, rot=0.4)
    ellipse(cx - 128, 392, 38, 22, FLOUR, a=0.85, rot=-0.3)
    speckles(rng, cx, 386, 170, 40, 60, 5)
    # flour smear on the left ear knob
    speckles(rng, cx - 196, 486, 26, 26, 16, 4)

    # ================= LOAF on tilted board =================
    # board (tilted, loaf sliding right/down)
    # lopsided loaf: tall fat left shoulder, sagging right haunch
    ellipse(492, 200, 222, 124, CRUST_D, rot=0.08)
    ellipse(480, 188, 216, 118, CRUST, rot=0.08)
    ellipse(650, 240, 120, 98, CRUST, rot=0.34)      # sagging haunch
    ellipse(664, 266, 102, 80, CRUST_D, rot=0.34, a=0.4)
    ellipse(700, 284, 68, 50, CRUST, rot=0.35)        # droop over board edge
    ellipse(442, 138, 158, 72, CRUST_L, rot=0.04, a=0.9)
    ellipse(392, 124, 92, 42, (244, 196, 120), rot=0.0, a=0.8)
    capsule(612, 196, 668, 282, 7, CRUST_D, a=0.55)  # sag crease
    # board under loaf, tilted so loaf slides right; hands grip below
    rrect(536, 312, 300, 24, 22, WOOD_L, rot=0.09)
    rrect(536, 322, 300, 15, 13, WOOD, rot=0.09)
    ellipse(700, 306, 66, 40, CRUST, rot=0.35)
    capsule(652, 272, 716, 330, 6, CRUST_D, a=0.35)  # droop fold
    speckles(rng, 700, 300, 52, 30, 22, 4, a=0.8)
    for hx, hy in [(cx - 262, 362), (cx + 272, 394)]:
        for dx in (-24, 0, 24):
            circle(hx + dx, hy - 34, 13, METAL)      # fingertips over board
    # flour dusting on crust
    speckles(rng, 492, 162, 180, 56, 80, 5, a=0.85)
    ellipse(552, 144, 70, 24, FLOUR, rot=0.12, a=0.5)
    # score marks (pale slashes)
    for (sx, sy, sr) in [(392, 150, 0.6), (488, 132, 0.55), (580, 144, 0.5)]:
        for t in range(9):
            u = t / 8 - 0.5
            ellipse(sx + u * 66 * math.cos(sr), sy + u * 66 * math.sin(sr)
                    - (0.25 - u * u) * 20 + 5, 15, 8, CRUST_D, rot=sr, a=0.6)
            ellipse(sx + u * 66 * math.cos(sr), sy + u * 66 * math.sin(sr)
                    - (0.25 - u * u) * 20, 16, 10, SCORE, rot=sr)
    # a few crumbs escaping
    for (px, py, pr) in [(812, 368, 9), (844, 402, 7), (788, 412, 6), (222, 330, 7)]:
        circle(px, py, pr, CRUST_L)
    # steam curls
    for sx in (420, 540, 650):
        for t in range(26):
            u = t / 25
            circle(sx + math.sin(u * 5.2) * 16, 68 - u * 52, 7 - u * 3,
                   (255, 252, 246), a=0.5 * (1 - u * 0.6))
    # sparkles of triumph
    sparkle(196, 250, 30)
    sparkle(806, 120, 24)
    sparkle(268, 110, 20)
    # flour dust in the air
    speckles(rng, 512, 480, 430, 400, 130, 3.6, a=0.5)


def downsample_and_write(path):
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i00 = ((y * SS) * SW + x * SS) * 3
            for c in range(3):
                out[(y * W + x) * 3 + c] = (
                    buf[i00 + c] + buf[i00 + 3 + c] +
                    buf[i00 + SW * 3 + c] + buf[i00 + SW * 3 + 3 + c]) // 4
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += out[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    n = downsample_and_write(path)
    print(f"wrote {path} {W}x{H} {n} bytes")


if __name__ == "__main__":
    main()
