#!/usr/bin/env python3
"""The Fridge at 3 A.M. - a hand-drawn scene rendered pixel by pixel.

Stdlib only. Draws a dark blue kitchen at 3 a.m.: one barefoot person in
striped pajamas, plate and fork in hand, negotiating with a wide-open
glowing fridge full of leftovers with opinions, while the cat supervises
from on top. Writes entry.png into $MAKEFUN_OUTPUT_DIR (default /output).
"""
import math
import os
import struct
import zlib

W, H = 1024, 768
BUF = bytearray(W * H * 3)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def px(x, y, c, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            BUF[i], BUF[i + 1], BUF[i + 2] = c[0], c[1], c[2]
        elif a > 0.0:
            BUF[i] = clamp(BUF[i] + (c[0] - BUF[i]) * a)
            BUF[i + 1] = clamp(BUF[i + 1] + (c[1] - BUF[i + 1]) * a)
            BUF[i + 2] = clamp(BUF[i + 2] + (c[2] - BUF[i + 2]) * a)


def mix(c1, c2, t):
    return tuple(clamp(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def rect(x0, y0, x1, y1, c, a=1.0):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            px(x, y, c, a)


def vgrad(x0, y0, x1, y1, top, bot):
    span = max(1, y1 - y0)
    for y in range(y0, y1):
        rect(x0, y, x1, y + 1, mix(top, bot, (y - y0) / span))


def hgrad(x0, y0, x1, y1, left, right):
    span = max(1, x1 - x0)
    for x in range(x0, x1):
        rect(x, y0, x + 1, y1, mix(left, right, (x - x0) / span))


def ellipse(cx, cy, rx, ry, c, a=1.0):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry if ry else 0
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(max(0.0, 1 - t * t))
        for x in range(int(cx - dx), int(cx + dx) + 1):
            px(x, y, c, a)


def circle(cx, cy, r, c, a=1.0):
    ellipse(cx, cy, r, r, c, a)


def ring(cx, cy, r, thick, c, a=1.0):
    for y in range(int(cy - r - thick), int(cy + r + thick) + 1):
        for x in range(int(cx - r - thick), int(cx + r + thick) + 1):
            d = math.hypot(x - cx, y - cy)
            if r - thick <= d <= r + thick:
                px(x, y, c, a)


def line(x0, y0, x1, y1, c, wdt=1, a=1.0):
    steps = int(max(abs(x1 - x0), abs(y1 - y0))) * 2 + 1
    r = wdt / 2.0
    for i in range(steps + 1):
        t = i / steps
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        if wdt <= 1:
            px(int(round(x)), int(round(y)), c, a)
        else:
            ellipse(x, y, r, r, c, a)


def poly(pts, c, a=1.0):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                px(x, y, c, a)


def rrect(x0, y0, x1, y1, r, c, a=1.0):
    rect(x0 + r, y0, x1 - r, y1, c, a)
    rect(x0, y0 + r, x1, y1 - r, c, a)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c, a)


def outline_rect(x0, y0, x1, y1, c, wdt=2, a=1.0):
    rect(x0, y0, x1, y0 + wdt, c, a)
    rect(x0, y1 - wdt, x1, y1, c, a)
    rect(x0, y0, x0 + wdt, y1, c, a)
    rect(x1 - wdt, y0, x1, y1, c, a)


# ---- tiny 5x7 bitmap font -------------------------------------------------
_FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11100 10010 10001 10001 10001 10010 11100",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010",
    "X": "10001 01010 00100 00100 00100 01010 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111",
    "3": "11111 00010 00100 00010 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    ".": "00000 00000 00000 00000 00000 01100 01100",
    "!": "00100 00100 00100 00100 00100 00000 00100",
    "?": "01110 10001 00001 00110 00100 00000 00100",
    "-": "00000 00000 00000 01110 00000 00000 00000",
    "'": "00100 00100 01000 00000 00000 00000 00000",
    ":": "00000 01100 01100 00000 01100 01100 00000",
    "/": "00001 00010 00010 00100 01000 01000 10000",
    "(": "00010 00100 01000 01000 01000 00100 00010",
    ")": "01000 00100 00010 00010 00010 00100 01000",
    ",": "00000 00000 00000 00000 01100 00100 01000",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def text(x, y, s, c, scale=2):
    cx = x
    for ch in s.upper():
        glyph = _FONT.get(ch, _FONT[" "]).split()
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    rect(cx + gx * scale, y + gy * scale,
                         cx + (gx + 1) * scale, y + (gy + 1) * scale, c)
        cx += 6 * scale
    return cx - x


def text_w(s, scale=2):
    return len(s) * 6 * scale - scale


# ---- palette ---------------------------------------------------------------
NAVY_D = (10, 16, 38)
NAVY = (18, 28, 58)
NAVY_L = (32, 46, 84)
WALL_TILE = (24, 38, 72)
FLOOR_D = (26, 24, 44)
FLOOR_L = (52, 44, 70)
WARM = (255, 196, 96)
WARM_L = (255, 232, 170)
CREAM = (255, 244, 205)
FRIDGE_OUT = (74, 96, 128)
FRIDGE_EDGE = (150, 180, 205)
INK = (12, 14, 30)
SKIN = (238, 183, 140)
SKIN_SH = (198, 138, 102)
HAIR = (52, 34, 30)
PJ = (64, 140, 150)
PJ_D = (42, 98, 112)
PJ_STRIPE = (240, 210, 120)
CAT = (16, 18, 34)


def face(cx, cy, mood, c=INK, s=1):
    """Tiny expression for a leftover with opinions."""
    if mood == "worried":
        line(cx - 9 * s, cy - 8 * s, cx - 3 * s, cy - 5 * s, c, 2)
        line(cx + 9 * s, cy - 8 * s, cx + 3 * s, cy - 5 * s, c, 2)
        circle(cx - 6 * s, cy, 2 * s, c)
        circle(cx + 6 * s, cy, 2 * s, c)
        for i in range(-6, 7):
            px(cx + i * s, cy + 8 * s + (2 if i % 4 in (1, 2) else 0), c)
            px(cx + i * s, cy + 8 * s + 1 + (2 if i % 4 in (1, 2) else 0), c)
    elif mood == "smug":
        line(cx - 9 * s, cy - 2 * s, cx - 3 * s, cy - 2 * s, c, 2)
        line(cx + 3 * s, cy - 2 * s, cx + 9 * s, cy - 2 * s, c, 2)
        for i in range(-6, 7):
            px(cx + i * s, cy + 6 * s - abs(i) // 3, c)
            px(cx + i * s, cy + 7 * s - abs(i) // 3, c)
    elif mood == "sleepy":
        line(cx - 9 * s, cy, cx - 3 * s, cy + 2 * s, c, 2)
        line(cx + 3 * s, cy + 2 * s, cx + 9 * s, cy, c, 2)
        circle(cx, cy + 8 * s, 3 * s, c)
    else:  # staring
        circle(cx - 6 * s, cy, 3 * s, (255, 255, 255))
        circle(cx + 6 * s, cy, 3 * s, (255, 255, 255))
        circle(cx - 5 * s, cy, 2 * s, c)
        circle(cx + 7 * s, cy, 2 * s, c)
        rect(cx - 4 * s, cy + 8 * s, cx + 5 * s, cy + 9 * s, c)


def draw_room():
    vgrad(0, 0, W, 612, NAVY_D, NAVY)
    # subtle wall tiles behind the counter
    for ty in range(330, 612, 46):
        line(0, ty, 560, ty, WALL_TILE, 1)
    for tx in range(0, 561, 64):
        line(tx, 330, tx, 612, WALL_TILE, 1)
    # floor with perspective boards
    vgrad(0, 612, W, H, FLOOR_L, FLOOR_D)
    for i, fx in enumerate(range(-260, 1300, 130)):
        line(512 + (fx - 512) // 3, 612, fx, H, (34, 30, 54), 3)
    for fy, a in ((640, 0.5), (678, 0.6), (724, 0.7)):
        line(0, fy, W, fy, (34, 30, 54), 2, a)
    rect(0, 606, W, 614, (8, 12, 30))
    # window, moon, stars (fixed positions, deterministic)
    rrect(38, 66, 216, 306, 10, (8, 12, 34))
    vgrad(48, 76, 206, 296, (16, 26, 64), (30, 48, 96))
    stars = [(70, 100), (96, 150), (150, 92), (182, 140), (66, 210),
             (120, 238), (190, 220), (88, 268), (168, 272), (132, 180)]
    for sx, sy in stars:
        px(sx, sy, (220, 230, 255)); px(sx + 1, sy, (220, 230, 255))
        px(sx, sy + 1, (180, 200, 240))
    circle(164, 122, 30, (240, 238, 210))
    circle(150, 112, 26, (22, 34, 76))  # crescent bite
    outline_rect(38, 66, 216, 306, (44, 60, 96), 6)
    line(127, 66, 127, 306, (44, 60, 96), 5)
    line(38, 186, 216, 186, (44, 60, 96), 5)
    rect(28, 300, 226, 314, (54, 70, 108))
    # a tiny plant on the sill, also awake
    poly([(66, 300), (98, 300), (92, 272), (72, 272)], (150, 84, 62))
    for dx, dy in ((-14, -34), (0, -44), (14, -34), (-7, -24), (8, -26)):
        line(82, 274, 82 + dx, 274 + dy, (62, 150, 96), 4)
        ellipse(82 + dx, 274 + dy, 9, 6, (84, 180, 112))
    # wall clock: exactly 3:00, the villain of the piece
    circle(316, 158, 56, (10, 14, 34))
    circle(316, 158, 52, (232, 234, 228))
    ring(316, 158, 52, 3, (90, 104, 140))
    for k in range(12):
        ang = k * math.pi / 6
        r1 = 40 if k % 3 == 0 else 44
        line(316 + r1 * math.sin(ang), 158 - r1 * math.cos(ang),
             316 + 48 * math.sin(ang), 158 - 48 * math.cos(ang), INK,
             4 if k % 3 == 0 else 2)
    line(316, 158, 316, 122, INK, 6)          # minute hand on 12
    line(316, 158, 346, 158, (196, 60, 60), 7)  # hour hand on 3
    circle(316, 158, 6, INK)
    # calendar with a promise nobody believes
    rrect(222, 250, 336, 356, 6, (226, 228, 222))
    rect(222, 250, 336, 276, (196, 70, 70))
    text(246, 258, "DIET", (255, 255, 255), 2)
    text(236, 290, "STARTS", INK, 2)
    text(230, 312, "TOMORROW", INK, 2)
    line(234, 342, 324, 342, (170, 174, 180), 2)
    # counter, cabinets, kettle, hanging pan
    rect(0, 452, 348, 472, (88, 104, 138))
    rect(0, 452, 348, 458, (140, 160, 190))
    vgrad(0, 472, 348, 640, (34, 48, 84), (22, 32, 62))
    for cx0 in (18, 126, 234):
        outline_rect(cx0, 492, cx0 + 96, 622, (58, 76, 114), 3)
        rect(cx0 + 34, 502, cx0 + 62, 508, (150, 168, 196))
    poly([(52, 452), (118, 452), (108, 402), (62, 402)], (120, 136, 164))
    rect(74, 388, 96, 404, (90, 104, 132))
    line(112, 420, 140, 404, (120, 136, 164), 9)
    line(58, 414, 36, 430, (90, 104, 132), 7)
    for i, sy in enumerate(range(372, 332, -12)):  # sleepy steam curls
        ellipse(86 + (10 if i % 2 else -10), sy, 7, 5, (190, 205, 235), 0.35)
    circle(196, 404, 34, (26, 32, 56))
    ring(196, 404, 34, 3, (96, 112, 146))
    line(196, 370, 196, 338, (96, 112, 146), 7)
    circle(268, 428, 24, (26, 32, 56))
    ring(268, 428, 24, 3, (96, 112, 146))
    line(268, 404, 268, 380, (96, 112, 146), 6)
    # rug the bare feet are avoiding (cold floor tiles beyond it)
    ellipse(400, 712, 230, 40, (66, 52, 96))
    ellipse(400, 712, 196, 31, (84, 64, 116))
    ellipse(400, 712, 150, 22, (66, 52, 96))


def draw_glow_and_spill():
    # halo around the fridge mouth
    for r in range(380, 170, -26):
        ellipse(705, 385, r, r * 0.92, WARM, 0.035)
    # warm pool spilling across the floor toward the viewer-left
    poly([(575, 655), (850, 655), (940, 768), (300, 768)], WARM, 0.16)
    poly([(590, 655), (835, 655), (880, 768), (400, 768)], WARM, 0.18)
    poly([(620, 655), (800, 655), (810, 768), (500, 768)], WARM_L, 0.20)
    # long shadow of the person thrown away from the light
    poly([(398, 676), (448, 676), (300, 768), (170, 768)], (6, 8, 22), 0.32)
    # cold mist curling out of the fridge base
    for mx, my, mr in ((600, 668, 42), (670, 678, 54), (750, 670, 46),
                       (820, 680, 40), (640, 694, 60), (740, 698, 64)):
        ellipse(mx, my, mr, mr // 3, (205, 226, 245), 0.08)
    # crumb trail: evidence of previous expeditions
    for cx, cy, r in ((520, 700, 3), (486, 716, 2), (548, 726, 3),
                      (452, 734, 2), (575, 742, 2), (415, 712, 2)):
        circle(cx, cy, r, (226, 190, 130), 0.8)


def shelf(y):
    rect(592, y, 822, y + 7, (196, 214, 226))
    rect(592, y + 7, 822, y + 10, (150, 172, 192))


def draw_food():
    # --- top shelf: takeout box (smug), dubious milk (worried), cake ---
    poly([(606, 262), (664, 262), (656, 206), (614, 206)], (250, 248, 240))
    poly([(614, 206), (656, 206), (668, 188), (602, 188)], (238, 232, 218))
    line(622, 188, 614, 168, (240, 200, 110), 4)   # escaped noodle
    line(614, 168, 630, 158, (240, 200, 110), 4)
    line(640, 188, 652, 166, (226, 182, 96), 4)
    face(635, 232, "smug")
    text(612, 246, "MINE", (196, 70, 70), 1)
    # milk carton with a question mark and a smell curl
    poly([(682, 262), (730, 262), (730, 200), (682, 200)], (236, 242, 248))
    poly([(682, 200), (730, 200), (718, 182), (694, 182)], (120, 170, 220))
    rect(682, 222, 730, 240, (120, 170, 220))
    text(700, 202, "?", (196, 70, 70), 2)
    face(706, 248, "worried")
    for i, sy in enumerate(range(176, 146, -10)):
        ellipse(706 + (8 if i % 2 else -8), sy, 6, 4, (150, 200, 150), 0.5)
    # cake slice, one bite already missing, single candle
    poly([(744, 262), (814, 262), (814, 216)], (246, 206, 160))
    poly([(744, 262), (814, 216), (814, 202), (744, 248)], (250, 170, 190))
    circle(806, 206, 12, CREAM)  # the bite
    circle(778, 224, 8, (200, 50, 70))
    line(778, 216, 782, 206, (80, 140, 80), 3)
    rect(759, 198, 767, 230, (240, 240, 250))
    ellipse(763, 186, 7, 12, (255, 170, 60))
    ellipse(763, 189, 3, 7, (255, 230, 160))
    shelf(262)
    # --- middle shelf: pizza, eggs, pickle jar ---
    poly([(600, 392), (676, 392), (638, 312)], (244, 196, 110))
    poly([(600, 392), (676, 392), (668, 378), (608, 378)], (214, 150, 84))
    for cx, cy in ((632, 356), (648, 372), (622, 376)):
        circle(cx, cy, 10, (196, 70, 60))
        circle(cx - 3, cy - 3, 3, (224, 120, 104))
    line(638, 312, 630, 296, (244, 210, 120), 5)  # cheese pull to nowhere
    face(638, 340, "staring")
    # egg carton, four eggs, one is dreaming
    rrect(688, 362, 762, 392, 6, (206, 190, 164))
    for i, ex in enumerate((700, 718, 736, 752)):
        ellipse(ex, 352, 10, 14, (252, 248, 238))
        ellipse(ex - 3, 346, 3, 5, (255, 255, 255))
    face(718, 352, "sleepy", s=1)
    text(742, 326, "Z", (120, 140, 190), 2)
    text(758, 312, "Z", (120, 140, 190), 1)
    # pickle jar, pickles pressed to the glass
    rrect(772, 316, 820, 392, 8, (190, 224, 210))
    rect(776, 306, 816, 318, (196, 70, 70))
    for px0 in (784, 798, 810):
        ellipse(px0, 356, 7, 30, (96, 160, 84))
        ellipse(px0 - 2, 340, 2, 10, (150, 205, 130))
    face(798, 352, "staring")
    shelf(392)
    # --- lower shelf: sad carrot, cheese, mystery bowl, sticky note ---
    # carrot lying down, greens drooping over the edge
    poly([(606, 500), (690, 486), (694, 502), (612, 520)], (238, 128, 54))
    for gx, gy in ((700, 462), (716, 474), (706, 488)):
        line(692, 494, gx, gy, (84, 170, 96), 5)
    face(640, 500, "sleepy")
    line(660, 492, 666, 508, (200, 96, 40), 3)
    line(676, 490, 682, 504, (200, 96, 40), 3)
    # cheese wedge with holes and confidence
    poly([(706, 522), (788, 522), (788, 466)], (250, 204, 84))
    poly([(706, 522), (788, 466), (788, 452), (706, 508)], (252, 220, 130))
    for cx, cy, r in ((756, 496, 9), (736, 508, 6), (772, 478, 5)):
        circle(cx, cy, r, (226, 170, 60))
    face(750, 502, "smug")
    # mystery bowl under cling film, labelled with dread
    poly([(792, 522), (820, 522), (814, 488), (798, 488)], (120, 150, 200))
    ellipse(806, 488, 14, 6, (200, 220, 235))
    text(796, 500, "???", INK, 1)
    shelf(522)
    # --- crisper drawer: greens and a note in the person's own hand ---
    rrect(600, 540, 814, 632, 10, (214, 232, 226))
    for gx in range(622, 800, 26):
        ellipse(gx, 576 + (gx % 3) * 6, 20, 15, (110, 190, 120), 0.75)
        ellipse(gx - 6, 568 + (gx % 3) * 6, 11, 9, (150, 215, 150), 0.8)
    rrect(600, 540, 814, 632, 10, (255, 255, 255), 0.0)
    outline_rect(600, 540, 814, 632, (170, 196, 196), 3)
    rect(696, 556, 698, 616, (170, 196, 196))
    # sticky note stuck to the drawer
    poly([(626, 556), (688, 550), (692, 606), (630, 612)], (252, 226, 110))
    text(634, 564, "DO NOT", INK, 1)
    text(634, 578, "EAT", INK, 1)
    text(634, 592, "- ME", (196, 70, 70), 1)


def draw_fridge():
    # body shell, lit rim on the side facing the room
    rrect(560, 108, 852, 662, 16, FRIDGE_OUT)
    rrect(560, 108, 852, 662, 16, FRIDGE_OUT)
    rect(560, 120, 574, 650, FRIDGE_EDGE)
    rect(560, 648, 852, 662, (52, 68, 96))
    # glowing cavity
    vgrad(586, 128, 828, 640, (255, 248, 222), (252, 226, 172))
    rect(586, 128, 600, 640, (255, 252, 238))
    # interior light bulb glow at top
    for r, a in ((90, 0.18), (60, 0.22), (34, 0.3)):
        ellipse(707, 146, r, r // 2, (255, 240, 190), a)
    circle(707, 140, 9, (255, 252, 230))
    draw_food()
    outline_rect(586, 128, 828, 640, (190, 170, 130), 3)
    # open door swung toward the viewer-right, in perspective
    poly([(852, 118), (982, 172), (982, 612), (852, 656)], (96, 122, 156))
    poly([(864, 140), (968, 188), (968, 592), (864, 634)], (250, 238, 204))
    # door shelves with bottles, skewed to match the door
    for sy, drop in ((250, 40), (380, 40), (510, 40)):
        poly([(870, sy), (962, sy + drop), (962, sy + drop + 12),
              (870, sy + 12)], (206, 220, 228))
    bottles = [(884, 196, (214, 90, 80)), (908, 202, (240, 190, 80)),
               (932, 208, (120, 190, 120)),
               (884, 326, (246, 214, 130)), (912, 332, (190, 90, 130)),
               (884, 456, (140, 180, 230)), (910, 462, (240, 150, 90)),
               (936, 468, (250, 240, 220))]
    for bx, by, bc in bottles:
        rrect(bx, by, bx + 20, by + 54, 5, bc)
        rect(bx + 6, by - 10, bx + 14, by + 2, bc)
        rect(bx + 5, by - 14, bx + 15, by - 9, (70, 80, 100))
        rect(bx + 3, by + 18, bx + 17, by + 34, (255, 252, 240), 0.85)
    face(894, 350, "worried")  # the mayo has seen things
    # door handle catching the light
    line(958, 300, 958, 420, (210, 226, 240), 7)
    line(958, 300, 958, 420, (255, 255, 255), 2)
    # magnets + shopping list on the visible side panel
    rect(566, 170, 586, 330, (84, 108, 140))
    for mx, my, mc in ((576, 196, (230, 90, 90)), (576, 238, (250, 200, 80)),
                       (576, 280, (110, 200, 140))):
        circle(mx, my, 5, mc)


def draw_cat():
    # sitting on top of the fridge, judging silently
    cx, base = 700, 114
    ellipse(cx, base - 20, 48, 25, CAT)                 # haunches
    ellipse(cx + 6, base - 48, 32, 29, CAT)             # chest
    circle(cx + 12, base - 80, 23, CAT)                 # head
    poly([(cx - 8, base - 94), (cx - 4, base - 114), (cx + 8, base - 98)], CAT)
    poly([(cx + 20, base - 100), (cx + 34, base - 116), (cx + 36, base - 92)], CAT)
    poly([(cx - 4, base - 96), (cx - 2, base - 108), (cx + 5, base - 97)],
         (190, 120, 130))
    poly([(cx + 25, base - 98), (cx + 32, base - 110), (cx + 33, base - 95)],
         (190, 120, 130))
    # warm rim light from the fridge mouth below
    line(cx + 30, base - 74, cx + 34, base - 30, WARM, 3, 0.8)
    line(cx - 36, base - 28, cx - 22, base - 6, WARM, 3, 0.6)
    # tail curled around the front, tip flicking
    for i in range(41):
        t = i / 40
        ang = math.pi * (0.15 + 0.85 * t)
        ellipse(cx + 4 + 46 * math.cos(ang), base - 4 - 12 * math.sin(ang),
                7, 6, CAT)
    ellipse(cx - 46, base - 16, 8, 6, CAT)
    # front paws together, very formal
    ellipse(cx + 2, base - 6, 10, 7, CAT)
    ellipse(cx + 24, base - 6, 10, 7, CAT)
    # unimpressed glowing eyes, half-lidded
    ellipse(cx + 2, base - 82, 6, 4, (255, 190, 80))
    ellipse(cx + 24, base - 82, 6, 4, (255, 190, 80))
    rect(cx - 5, base - 88, cx + 9, base - 83, CAT)
    rect(cx + 17, base - 88, cx + 31, base - 83, CAT)
    circle(cx + 13, base - 72, 3, (190, 120, 130))
    for sgn in (-1, 1):  # whiskers
        for dy in (-3, 2):
            line(cx + 13 + sgn * 8, base - 72 + dy,
                 cx + 13 + sgn * 34, base - 74 + dy * 2,
                 (200, 210, 230), 1, 0.7)


def draw_person():
    # barefoot, striped pajamas, plate out like an offering
    # --- legs (one foot flat, one on tiptoe: stealth mode) ---
    poly([(398, 520), (436, 520), (430, 648), (402, 648)], PJ_D)   # back leg
    poly([(438, 520), (478, 520), (486, 636), (452, 640)], PJ)     # front leg
    for sy in range(540, 640, 24):  # pajama stripes
        line(400, sy, 432, sy - 4, PJ_STRIPE, 5, 0.55)
        line(446, sy, 482, sy - 4, PJ_STRIPE, 5, 0.55)
    rect(400, 638, 432, 652, PJ_STRIPE)   # cuffs
    rect(450, 628, 488, 642, PJ_STRIPE)
    # bare feet
    ellipse(410, 666, 27, 10, SKIN)
    for i in range(4):
        circle(434 - i * 3, 663 + i * 2, 4, SKIN)
        circle(434 - i * 3, 663 + i * 2, 1, SKIN_SH)
    ellipse(478, 656, 22, 9, SKIN)        # tiptoe foot, heel up
    poly([(458, 642), (486, 648), (494, 660), (466, 660)], SKIN)
    for i in range(4):
        circle(495 - i * 3, 657 + i * 2, 4, SKIN)
    ellipse(430, 682, 78, 10, (6, 8, 22), 0.5)  # contact shadow
    # --- torso, leaning hungrily toward the light ---
    poly([(392, 356), (470, 344), (486, 528), (396, 536)], PJ)
    poly([(392, 356), (424, 350), (428, 532), (396, 536)], PJ_D)  # shade side
    for sy in range(386, 524, 26):
        line(396, sy, 482, sy - 8, PJ_STRIPE, 6, 0.5)
    line(452, 352, 464, 530, PJ_D, 4)     # button placket
    for by in range(384, 516, 34):
        circle(456 + (by - 384) // 22, by, 4, (240, 240, 230))
    poly([(428, 344), (458, 342), (444, 374)], SKIN)  # open collar V
    line(428, 344, 444, 374, PJ_STRIPE, 4)
    line(458, 342, 444, 374, PJ_STRIPE, 4)
    # pocket with a emergency biscuit already in it
    outline_rect(404, 452, 440, 492, PJ_D, 3)
    circle(422, 452, 12, (222, 178, 116))
    for dx, dy in ((-5, -3), (4, -5), (0, 3), (6, 4)):
        circle(422 + dx, 452 + dy, 2, (120, 80, 50))
    # --- far arm: fork raised like a duelling sword ---
    line(410, 380, 362, 448, PJ_D, 26)
    line(362, 448, 352, 392, SKIN_SH, 17)
    circle(352, 388, 12, SKIN_SH)
    line(354, 390, 338, 326, (40, 48, 72), 9)      # fork outline
    line(352, 388, 336, 324, (214, 226, 240), 5)   # fork handle
    for dx in (-9, -3, 3, 9):
        line(336 + dx, 326, 334 + dx, 296, (40, 48, 72), 6)
        line(336 + dx, 326, 334 + dx, 296, (228, 238, 250), 3)
    line(325, 328, 347, 328, (228, 238, 250), 5)
    # --- near arm: empty plate extended toward the fridge ---
    line(462, 378, 522, 428, PJ, 27)
    line(478, 392, 500, 410, PJ_STRIPE, 6, 0.45)
    line(522, 428, 556, 420, SKIN, 16)
    circle(556, 420, 11, SKIN)
    ellipse(574, 414, 46, 13, (238, 240, 244))     # the hopeful plate
    ellipse(574, 411, 34, 9, (214, 220, 230))
    ellipse(574, 410, 20, 5, (238, 240, 244))
    # --- head in profile, lit warm from the right ---
    ellipse(440, 292, 42, 50, SKIN)
    ellipse(468, 300, 24, 40, mix(SKIN, WARM_L, 0.45))  # fridge-lit cheek
    poly([(474, 288), (496, 306), (474, 314)], SKIN)    # nose
    ellipse(448, 330, 20, 16, SKIN)                      # jaw
    circle(420, 300, 10, SKIN_SH)                        # ear
    circle(420, 300, 5, mix(SKIN_SH, HAIR, 0.4))
    # bed-head hair, several rebellious spikes
    ellipse(430, 252, 44, 30, HAIR)
    poly([(396, 268), (388, 214), (416, 248)], HAIR)
    poly([(420, 240), (428, 196), (446, 236)], HAIR)
    poly([(452, 238), (474, 202), (478, 244)], HAIR)
    poly([(398, 292), (392, 240), (420, 262), (424, 300)], HAIR)
    ellipse(466, 256, 18, 14, HAIR)
    # half-asleep eye, raised brow, small negotiating mouth
    line(452, 286, 472, 288, INK, 4)
    circle(464, 293, 4, INK)
    line(450, 272, 474, 266, HAIR, 5)
    ellipse(472, 326, 7, 5, (150, 80, 70))
    ellipse(456, 312, 10, 6, (240, 150, 130), 0.55)  # cheek flush
    # a single sweat drop of pure temptation
    poly([(492, 262), (486, 280), (498, 280)], (170, 215, 250))
    circle(492, 281, 6, (170, 215, 250))
    # slippers abandoned behind: stealth required bare feet
    ellipse(330, 668, 34, 12, (196, 90, 110))
    ellipse(318, 660, 20, 10, (220, 120, 140))
    ellipse(292, 690, 34, 12, (196, 90, 110))
    ellipse(304, 698, 20, 9, (160, 70, 90))  # one flipped over


def draw_thought():
    # thought bubble: the lie we tell ourselves
    for cx, cy, r in ((470, 196, 8), (448, 168, 12), (424, 138, 17)):
        circle(cx, cy, r, (238, 242, 250))
        ring(cx, cy, r, 2, (170, 184, 214))
    rrect(210, 34, 466, 110, 34, (238, 242, 250))
    for cx, cy, r in ((246, 48, 26), (344, 38, 30), (434, 52, 24),
                       (264, 98, 22), (414, 96, 22)):
        circle(cx, cy, r, (238, 242, 250))
    text(248, 54, "JUST A", INK, 3)
    text(248, 78, "SNACK...", INK, 3)


def draw_vignette():
    for y in range(H):
        for x in range(0, W, 4):
            d = math.hypot((x - 620) / 760, (y - 380) / 560)
            if d > 0.72:
                a = min(0.5, (d - 0.72) * 1.1)
                for dx in range(4):
                    px(x + dx, y, (4, 6, 18), a)


def render():
    draw_room()
    draw_glow_and_spill()
    draw_fridge()
    draw_cat()
    draw_person()
    draw_thought()
    draw_vignette()


def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += BUF[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    render()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.chmod(out_dir, 0o755)
    except OSError:
        pass
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png_bytes())
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
