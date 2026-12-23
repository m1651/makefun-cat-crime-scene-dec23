#!/usr/bin/env python3
"""Cat Crime Scene: Wordless Comedy.

Draws one 1024x1024 PNG: a smug orange cat sitting with its chin in the
air between an overturned flowerpot and a spilled coffee cup, soil on its
paw, a leaf on its head, paw prints leading straight to it, and plain
yellow evidence markers around the mess. No words anywhere.

Pure standard library: shapes are scanline-rasterised at 2x and averaged
down for anti-aliasing, then encoded as a PNG with zlib.
"""
import math
import os
import struct
import zlib

S = 2                      # supersampling factor
W = H = 1024
CW, CH = W * S, H * S
buf = bytearray(CW * CH * 3)


def C(hexstr):
    return bytes((int(hexstr[1:3], 16), int(hexstr[3:5], 16), int(hexstr[5:7], 16)))


INK = C("#33231a")         # warm near-black outline
CREAM = C("#fdf3df")
WALL = C("#f7e3bd")
WALL2 = C("#f2d5a0")
TEAL = C("#2e7d7b")
TEAL_D = C("#22605e")
FLOOR = C("#b97a4a")
FLOOR_D = C("#a3663a")
RUG = C("#c94f42")
RUG_D = C("#a93e33")
ORANGE = C("#f39c3c")
ORANGE_D = C("#d97c22")
ORANGE_L = C("#ffb45e")
PINK = C("#f6a5a0")
TERRA = C("#c65a35")
TERRA_D = C("#a34427")
SOIL = C("#5a3a24")
SOIL_D = C("#402818")
LEAF = C("#4d9b4d")
LEAF_D = C("#35703a")
COFFEE = C("#6b3f22")
COFFEE_L = C("#8a5a33")
YELLOW = C("#ffd23e")
WHITE = C("#fffaf0")
GOLD = C("#f2b63c")


def span(y, x0, x1, col):
    """Fill one horizontal run in supersampled coordinates."""
    if y < 0 or y >= CH:
        return
    x0 = max(0, int(x0))
    x1 = min(CW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = col * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x * S, (x + w) * S - 1, col)


def ellipse(cx, cy, rx, ry, col, rot=0.0):
    if rot == 0.0:
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            t = ((yy / S - cy) / ry) ** 2
            if t >= 1:
                continue
            dx = rx * math.sqrt(1 - t)
            span(yy, (cx - dx) * S, (cx + dx) * S, col)
    else:
        pts = []
        for i in range(72):
            a = 2 * math.pi * i / 72
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                        cy + ex * math.sin(rot) + ey * math.cos(rot)))
        polygon(pts, col)


def polygon(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i] * S, xs[i + 1] * S, col)


def line(x1, y1, x2, y2, width, col, cap=True):
    """Thick line as a polygon with round caps."""
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln * width / 2, dx / ln * width / 2
    polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
             (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    if cap:
        ellipse(x1, y1, width / 2, width / 2, col)
        ellipse(x2, y2, width / 2, width / 2, col)


def curve(pts, width, col):
    """Smooth thick polyline through points (Catmull-Rom-ish sampling)."""
    for i in range(len(pts) - 1):
        p0 = pts[max(0, i - 1)]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[min(len(pts) - 1, i + 2)]
        prev = None
        for j in range(21):
            t = j / 20
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t * t +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t ** 3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t * t +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t ** 3)
            if prev:
                line(prev[0], prev[1], x, y, width, col, cap=False)
            ellipse(x, y, width / 2, width / 2, col)
            prev = (x, y)


def blob(cx, cy, rx, ry, wobble, seed, col):
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        r = 1 + wobble * math.sin(a * 3 + seed) + wobble * 0.6 * math.sin(a * 5 + seed * 2)
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    polygon(pts, col)


def outlined_ellipse(cx, cy, rx, ry, col, ow=7, rot=0.0):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, col, rot)


def paw_print(cx, cy, scale, rot, col):
    """One incriminating paw print: main pad plus four toes."""
    def place(dx, dy, rx, ry):
        x = cx + (dx * math.cos(rot) - dy * math.sin(rot)) * scale
        y = cy + (dx * math.sin(rot) + dy * math.cos(rot)) * scale
        ellipse(x, y, rx * scale, ry * scale, col, rot)
    place(0, 6, 17, 13)
    for dx, dy in ((-20, -10), (-7, -17), (7, -17), (20, -10)):
        place(dx, dy, 7.5, 9.5)


def leaf(cx, cy, length, width, rot, col=LEAF):
    pts = []
    for i in range(25):
        t = i / 24
        wdt = width * math.sin(math.pi * t) ** 0.8
        pts.append((cx + (t - 0.5) * length * math.cos(rot) - wdt * math.sin(rot),
                    cy + (t - 0.5) * length * math.sin(rot) + wdt * math.cos(rot)))
    for i in range(24, -1, -1):
        t = i / 24
        wdt = width * math.sin(math.pi * t) ** 0.8
        pts.append((cx + (t - 0.5) * length * math.cos(rot) + wdt * math.sin(rot),
                    cy + (t - 0.5) * length * math.sin(rot) - wdt * math.cos(rot)))
    polygon(pts, col)
    tip = (cx + 0.5 * length * math.cos(rot), cy + 0.5 * length * math.sin(rot))
    base = (cx - 0.5 * length * math.cos(rot), cy - 0.5 * length * math.sin(rot))
    line(base[0], base[1], tip[0], tip[1], 4, LEAF_D)


def marker(cx, cy, scale=1.0):
    """Plain yellow evidence tent marker (deliberately numberless)."""
    w, h = 62 * scale, 74 * scale
    polygon([(cx - w / 2 - 5, cy + 4), (cx, cy - h - 5), (cx + w / 2 + 5, cy + 4)], INK)
    polygon([(cx - w / 2, cy), (cx, cy - h), (cx + w / 2, cy)], YELLOW)
    polygon([(cx, cy - h), (cx + w / 2, cy), (cx + 8 * scale, cy)], C("#eab82e"))
    line(cx, cy - h + 8 * scale, cx + 8 * scale, cy - 4 * scale, 4 * scale, INK)


def tape(x, y, length, rot):
    """Striped crime-scene tape band, clipped stripes, no lettering."""
    h = 46
    def tr(lx, ly):
        return (x + lx * math.cos(rot) - ly * math.sin(rot),
                y + lx * math.sin(rot) + ly * math.cos(rot))
    polygon([tr(-6, -h / 2 - 6), tr(length + 6, -h / 2 - 6),
             tr(length + 6, h / 2 + 6), tr(-6, h / 2 + 6)], INK)
    polygon([tr(0, -h / 2), tr(length, -h / 2), tr(length, h / 2), tr(0, h / 2)], YELLOW)
    lx = -h
    while lx < length:
        # diagonal black stripe, clipped to the band by construction
        pts = []
        for (px, py) in ((lx, -h / 2), (lx + 26, -h / 2),
                         (lx + 26 + h * 0.7, h / 2), (lx + h * 0.7, h / 2)):
            pts.append(tr(max(0, min(length, px)), py))
        polygon(pts, INK)
        lx += 78


def draw():
    # ---- room -------------------------------------------------------------
    rect(0, 0, W, 700, WALL)
    # subtle wall stripes
    for x in range(40, W, 128):
        rect(x, 0, 34, 700, WALL2)
    # wainscot + skirting
    rect(0, 640, W, 66, TEAL)
    rect(0, 640, W, 10, TEAL_D)
    rect(0, 696, W, 12, INK)
    # floor planks
    rect(0, 708, W, H - 708, FLOOR)
    for i, y in enumerate(range(752, H, 56)):
        rect(0, y, W, 6, FLOOR_D)
        for x in range((i * 173) % 340, W, 340):
            rect(x, y - 44, 6, 44, FLOOR_D)
    # rug
    ellipse(512, 892, 452, 118, RUG_D)
    ellipse(512, 886, 452, 118, RUG)
    ellipse(512, 886, 392, 92, C("#d65f4e"))
    ellipse(512, 886, 330, 68, RUG)

    # crooked picture frame on the wall (collateral damage)
    fx, fy, fr = 150, 190, -0.16
    def ftr(lx, ly):
        return (fx + lx * math.cos(fr) - ly * math.sin(fr),
                fy + lx * math.sin(fr) + ly * math.cos(fr))
    polygon([ftr(-118, -92), ftr(118, -92), ftr(118, 92), ftr(-118, 92)], INK)
    polygon([ftr(-104, -78), ftr(104, -78), ftr(104, 78), ftr(-104, 78)], C("#8a5a33"))
    polygon([ftr(-88, -62), ftr(88, -62), ftr(88, 62), ftr(-88, 62)], C("#bfe3e0"))
    # little painted hills + sun inside the frame
    sun = ftr(48, -30)
    ellipse(sun[0], sun[1], 22, 22, GOLD)
    polygon([ftr(-88, 62), ftr(-30, -6), ftr(28, 62)], LEAF)
    polygon([ftr(-6, 62), ftr(46, 2), ftr(88, 62)], LEAF_D)
    # paw print stamped on the wall beside the frame
    paw_print(330, 150, 0.85, 0.5, SOIL)

    # round window, right side, curtains askew
    outlined_ellipse(862, 196, 108, 108, C("#bfe3e0"), 10)
    ellipse(862, 196, 108, 108, C("#d8f0ee"))
    ellipse(820, 160, 30, 30, GOLD)
    line(862, 92, 862, 300, 10, INK)
    line(758, 196, 966, 196, 10, INK)
    polygon([(742, 84), (806, 84), (786, 250), (742, 300)], RUG)
    polygon([(982, 84), (922, 84), (946, 210), (982, 268)], RUG_D)

    # ---- the mess: coffee, left ------------------------------------------
    blob(212, 872, 168, 52, 0.16, 1.7, COFFEE)
    blob(196, 862, 128, 38, 0.14, 4.1, COFFEE_L)
    blob(430, 902, 58, 20, 0.2, 2.9, COFFEE)
    for (dx, dy, r) in ((392, 838, 11), (448, 862, 8), (70, 806, 9),
                        (120, 788, 6), (352, 806, 7)):
        ellipse(dx, dy, r, r * 0.75, COFFEE)
    curve([(96, 866), (180, 850), (268, 862)], 9, C("#c08b57"))
    curve([(140, 892), (220, 882), (300, 890)], 7, C("#c08b57"))
    # tipped cup on its side, mouth toward the puddle
    cup = [(150, 742), (268, 716), (288, 806), (172, 840)]
    polygon([(x - 6, y - 6) for x, y in cup], INK)
    polygon(cup, WHITE)
    polygon([(150, 742), (268, 716), (276, 752), (160, 780)], TEAL)
    ellipse(212, 786, 30, 30, GOLD)          # sun motif on the mug
    ellipse(274, 760, 22, 48, INK, rot=0.22)
    ellipse(274, 760, 14, 39, COFFEE, rot=0.22)
    # handle sticking out to the left, unmistakably a mug handle
    curve([(158, 762), (104, 748), (96, 796), (148, 818)], 19, INK)
    curve([(158, 762), (104, 748), (96, 796), (148, 818)], 10, WHITE)
    # broken saucer shard beside it
    polygon([(300, 846), (356, 832), (340, 862), (292, 864)], INK)
    polygon([(302, 844), (348, 834), (338, 856), (296, 858)], WHITE)

    # ---- the mess: flowerpot, right --------------------------------------
    # soil spill spreading left toward the cat
    blob(742, 884, 196, 56, 0.18, 0.6, SOIL)
    blob(712, 872, 140, 40, 0.15, 3.3, SOIL_D)
    for (dx, dy, r) in ((560, 908, 13), (606, 852, 10), (520, 864, 8),
                        (880, 920, 12), (640, 922, 9), (486, 918, 7)):
        ellipse(dx, dy, r, r * 0.7, SOIL)
    # splayed plant leaves flopping out of the pot mouth, high and wide
    leaf(648, 736, 210, 38, 2.85)
    leaf(682, 688, 190, 34, 2.40)
    leaf(700, 792, 180, 32, 3.10, LEAF_D)
    leaf(748, 664, 160, 30, 2.00)
    leaf(806, 656, 140, 27, 1.55, LEAF_D)
    # pot body lying on its side: wide mouth left, narrow base right
    pot = [(748, 700), (912, 756), (892, 850), (736, 862)]
    polygon([(x + 6, y - 6) for x, y in pot], INK)
    polygon(pot, TERRA)
    polygon([(748, 700), (912, 756), (906, 792), (744, 748)], TERRA_D)
    polygon([(740, 824), (896, 818), (892, 850), (736, 862)], C("#d1704a"))
    # fat rim at the mouth with soil heaped inside
    ellipse(744, 780, 42, 88, INK, rot=0.10)
    ellipse(744, 780, 34, 79, TERRA_D, rot=0.10)
    ellipse(742, 780, 24, 64, SOIL_D, rot=0.10)
    for (dx, dy, r) in ((736, 736, 9), (752, 776, 11), (734, 818, 8), (756, 828, 7)):
        ellipse(dx, dy, r, r * 0.8, SOIL)
    # granular soil spilled in front of the mouth
    for (dx, dy, r) in ((668, 902, 16), (716, 922, 13), (620, 928, 11),
                        (772, 908, 12), (700, 884, 10), (824, 930, 10)):
        ellipse(dx, dy, r, r * 0.72, SOIL)
        ellipse(dx - r * 0.3, dy - r * 0.25, r * 0.4, r * 0.3, C("#7a5638"))
    # crack on the pot
    curve([(842, 776), (822, 800), (838, 824), (820, 848)], 6, INK)
    curve([(838, 824), (862, 838)], 5, INK)
    # one brave flower still attached, drooping
    curve([(756, 700), (806, 640), (852, 632)], 9, LEAF_D)
    for a in range(6):
        ang = a * math.pi / 3
        ellipse(872 + 30 * math.cos(ang), 630 + 30 * math.sin(ang), 23, 16, PINK, rot=ang)
    ellipse(872, 630, 17, 17, GOLD)

    # ---- paw-print trail: from the soil, straight to the cat -------------
    # Big prints with a pale halo so the trail reads instantly against the
    # red rug and brown floor: coffee prints arc in from the left spill,
    # soil prints arc in from the right, both ending at the suspect's feet.
    for (px, py, rot, col) in ((178, 948, 1.85, COFFEE),
                               (288, 972, 1.55, COFFEE),
                               (386, 984, 1.85, COFFEE),
                               (850, 948, -1.9, SOIL_D),
                               (740, 974, -1.6, SOIL_D),
                               (640, 986, -1.9, SOIL_D)):
        paw_print(px, py, 1.24, rot, CREAM)
        paw_print(px, py, 1.06, rot, col)

    # ---- the suspect -------------------------------------------------------
    cx = 512
    # tail curling round the front, tip flicking up in disdain
    curve([(648, 806), (740, 856), (724, 934), (596, 968), (452, 962),
           (392, 934)], 60, INK)
    curve([(648, 806), (740, 856), (724, 934), (596, 968), (452, 962),
           (392, 934)], 44, ORANGE)
    for (tx, ty, a) in ((724, 896, 0.5), (676, 944, 0.2), (596, 960, 0.0),
                        (508, 962, -0.1)):
        line(tx - 20 * math.sin(a), ty - 20, tx + 6, ty + 18, 14, ORANGE_D)
    ellipse(388, 930, 32, 24, CREAM, rot=-0.5)

    # haunches
    outlined_ellipse(cx - 128, 830, 96, 104, ORANGE, 8, rot=0.25)
    outlined_ellipse(cx + 128, 830, 96, 104, ORANGE, 8, rot=-0.25)
    for sgn in (-1, 1):
        for i in range(3):
            line(cx + sgn * (168 - i * 6), 786 + i * 34,
                 cx + sgn * (196 - i * 6), 800 + i * 34, 12, ORANGE_D)

    # body: proud pear, chest puffed out
    body = []
    for i in range(49):
        a = 2 * math.pi * i / 48
        rx = 148 - 34 * max(0.0, -math.sin(a))     # narrower at the shoulders
        body.append((cx + rx * math.cos(a), 712 + 196 * math.sin(a)))
    polygon([(x + (9 if x > cx else -9), y + (9 if y > 712 else -9)) for x, y in body], INK)
    polygon(body, ORANGE)
    # cream chest bib
    ellipse(cx, 716, 82, 150, CREAM)
    ellipse(cx, 610, 62, 74, CREAM)

    # front legs planted straight and prim
    for sgn in (-1, 1):
        lx = cx + sgn * 58
        rect(lx - 33, 726, 66, 196, INK)
        rect(lx - 25, 726, 50, 196, ORANGE)
        outlined_ellipse(lx, 930, 44, 26, ORANGE_L, 7)
        for t in (-16, 0, 16):
            line(lx + t, 916, lx + t, 938, 6, INK)
    # soil caked on the right paw (the smoking gun)
    blob(cx + 62, 930, 28, 15, 0.25, 5.0, SOIL)
    blob(cx - 58, 934, 20, 11, 0.25, 2.0, COFFEE)

    # collar + bell
    curve([(cx - 92, 540), (cx, 578), (cx + 92, 540)], 26, TEAL)
    outlined_ellipse(cx, 584, 24, 24, GOLD, 6)
    line(cx - 14, 594, cx + 14, 594, 6, INK)
    ellipse(cx, 604, 6, 6, INK)

    # head held high
    hy = 408
    # ears
    for sgn in (-1, 1):
        ear = [(cx + sgn * 52, hy - 96), (cx + sgn * 138, hy - 196),
               (cx + sgn * 152, hy - 52)]
        polygon([(x + sgn * 7, y - 7) for x, y in ear], INK)
        polygon(ear, ORANGE)
        inner = [(cx + sgn * 76, hy - 96), (cx + sgn * 126, hy - 164),
                 (cx + sgn * 132, hy - 72)]
        polygon(inner, PINK)
    outlined_ellipse(cx, hy, 152, 132, ORANGE, 9)
    # forehead stripes
    for dx, ln in ((-52, 44), (0, 54), (52, 44)):
        line(cx + dx, hy - 126, cx + dx, hy - 126 + ln, 14, ORANGE_D)
    for sgn in (-1, 1):
        line(cx + sgn * 138, hy - 30, cx + sgn * 104, hy - 18, 12, ORANGE_D)
        line(cx + sgn * 140, hy + 16, cx + sgn * 106, hy + 22, 12, ORANGE_D)
    # muzzle lifted: cream chin patch high on the face
    ellipse(cx, hy + 58, 88, 62, CREAM)
    # eyes shut in serene innocence, brows arched
    for sgn in (-1, 1):
        ex = cx + sgn * 62
        curve([(ex - 34, hy - 34), (ex, hy - 12), (ex + 34, hy - 34)], 11, INK)
        curve([(ex - 30, hy - 74), (ex, hy - 88), (ex + 30, hy - 74)], 8, ORANGE_D)
    # nose pointing at the ceiling, tiny smug mouth
    polygon([(cx - 17, hy + 26), (cx + 17, hy + 26), (cx, hy + 46)], INK)
    polygon([(cx - 12, hy + 28), (cx + 12, hy + 28), (cx, hy + 42)], C("#e56b6b"))
    curve([(cx, hy + 46), (cx, hy + 58)], 6, INK)
    curve([(cx, hy + 58), (cx - 20, hy + 72), (cx - 38, hy + 62)], 7, INK)
    curve([(cx, hy + 58), (cx + 20, hy + 72), (cx + 38, hy + 62)], 7, INK)
    # whiskers, perfectly unbothered
    for sgn in (-1, 1):
        for dy, tilt in ((-6, -14), (12, 2), (30, 18)):
            line(cx + sgn * 66, hy + 44 + dy, cx + sgn * 196, hy + 44 + dy + tilt,
                 6, INK)
    # soil smudge on one cheek + a leaf stuck on the head
    blob(cx + 118, hy + 96, 18, 12, 0.3, 1.2, SOIL)
    ellipse(cx + 92, hy + 66, 7, 5, SOIL)
    leaf(cx - 66, hy - 138, 96, 24, -0.7)

    # ---- crime-scene dressing ----------------------------------------------
    marker(664, 990, 1.1)
    marker(376, 914, 1.05)
    marker(316, 720, 0.95)
    marker(902, 906, 1.05)
    # tape strung across the top corners
    tape(-30, 52, 330, 0.30)
    tape(1054, 52, 330, math.pi - 0.30)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for ch in range(3):
                raw.append((buf[i0 + ch] + buf[i0 + 3 + ch] +
                            buf[i1 + ch] + buf[i1 + 3 + ch] + 2) // 4)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


if __name__ == "__main__":
    draw()
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    size = write_png(out)
    print(f"wrote {out}: {W}x{H}, {size} bytes")
