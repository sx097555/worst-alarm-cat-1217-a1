#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

A frantic twin-bell alarm clock screams, bangs a saucepan and tugs the
blanket, while a fat orange cat in earmuffs sleeps blissfully on.
Caption-free, original characters, pure Python standard library:
a tiny supersampling rasterizer plus a hand-rolled PNG encoder.
Writes /output/entry.png (1024x1024).
"""
import math
import os
import struct
import zlib

SS = 2                      # supersampling factor
W = H = 1024
CW = W * SS
canvas = bytearray(CW * CW * 3)


def blend(x, y, c, a=1.0):
    if 0 <= x < CW and 0 <= y < CW:
        i = (y * CW + x) * 3
        if a >= 1.0:
            canvas[i], canvas[i + 1], canvas[i + 2] = c
        else:
            canvas[i] = int(canvas[i] * (1 - a) + c[0] * a)
            canvas[i + 1] = int(canvas[i + 1] * (1 - a) + c[1] * a)
            canvas[i + 2] = int(canvas[i + 2] * (1 - a) + c[2] * a)


def ellipse(cx, cy, rx, ry, c, a=1.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = int(cy - ry), int(cy + ry)
    for y in range(max(0, y0), min(CW, y1 + 1)):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        x0, x1 = max(0, int(cx - dx)), min(CW - 1, int(cx + dx))
        i = (y * CW + x0) * 3
        if a >= 1.0:
            row = bytes(c) * (x1 - x0 + 1)
            canvas[i:i + len(row)] = row
        else:
            for x in range(x0, x1 + 1):
                blend(x, y, c, a)


def rot_ellipse(cx, cy, rx, ry, deg, c, a=1.0):
    th = math.radians(deg)
    co, si = math.cos(th), math.sin(th)
    r = max(rx, ry)
    for yy in range(int((cy - r) * SS), int((cy + r) * SS) + 1):
        for xx in range(int((cx - r) * SS), int((cx + r) * SS) + 1):
            dx, dy = xx / SS - cx, yy / SS - cy
            u = (dx * co + dy * si) / rx
            v = (-dx * si + dy * co) / ry
            if u * u + v * v <= 1.0:
                blend(xx, yy, c, a)


def poly(pts, c, a=1.0):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(CW, int(max(ys)) + 1)):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            x0, x1 = max(0, int(nodes[i])), min(CW - 1, int(nodes[i + 1]))
            if x1 < x0:
                continue
            j = (y * CW + x0) * 3
            if a >= 1.0:
                row = bytes(c) * (x1 - x0 + 1)
                canvas[j:j + len(row)] = row
            else:
                for x in range(x0, x1 + 1):
                    blend(x, y, c, a)


def line(p1, p2, w, c, a=1.0):
    dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(2, int(dist / max(1.0, w * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        ellipse(p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t,
                w / 2, w / 2, c, a)


def arc(cx, cy, r, a1, a2, w, c, alpha=1.0):
    steps = max(8, int(abs(a2 - a1) * r / max(1.0, w * 0.35)))
    for i in range(steps + 1):
        t = math.radians(a1 + (a2 - a1) * i / steps)
        ellipse(cx + r * math.cos(t), cy + r * math.sin(t), w / 2, w / 2, c, alpha)


def bezier(p0, p1, p2, w, c, a=1.0):
    steps = 60
    prev = p0
    for i in range(1, steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        line(prev, (x, y), w, c, a)
        prev = (x, y)


def ring(cx, cy, r, w, c, a=1.0):
    arc(cx, cy, r, 0, 360, w, c, a)


# palette
INK = (38, 30, 58)
RED = (232, 64, 64)
DRED = (178, 38, 48)
CREAM = (255, 243, 214)
GOLD = (255, 190, 60)
DGOLD = (222, 144, 32)
ORANGE = (247, 145, 45)
DORANGE = (214, 105, 28)
LORANGE = (255, 183, 92)
PINK = (255, 138, 168)
BLUE = (84, 130, 220)
DBLUE = (52, 88, 178)
TEAL = (46, 178, 168)
YELLOW = (255, 214, 64)
WHITE = (255, 255, 255)
GRAY = (168, 176, 196)
DGRAY = (104, 112, 140)


def background():
    top, bot = (30, 32, 84), (86, 52, 122)
    for y in range(CW):
        t = y / CW
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        i = y * CW * 3
        canvas[i:i + CW * 3] = bytes(c) * CW
    # stars
    import random
    rng = random.Random(7)
    for _ in range(90):
        x, y = rng.uniform(10, 1014), rng.uniform(10, 620)
        r = rng.uniform(1.6, 3.6)
        ellipse(x, y, r, r, (255, 240, 190), 0.75)
    # crescent moon, top left
    ellipse(105, 105, 52, 52, (255, 232, 150))
    ellipse(132, 92, 46, 46, (36, 36, 92))
    # floor + rug
    poly([(0, 800), (1024, 800), (1024, 1024), (0, 1024)], (58, 40, 92))
    ellipse(540, 888, 500, 92, (44, 120, 128))
    ellipse(540, 888, 430, 70, (56, 148, 152))
    ellipse(540, 888, 340, 48, (44, 120, 128))
    # failed attempts littering the rug: tipped bucket + puddle, a feather
    ellipse(300, 918, 95, 20, (120, 205, 255), 0.55)
    ellipse(365, 928, 55, 13, (120, 205, 255), 0.45)
    poly([(185, 858), (268, 838), (282, 902), (205, 918)], DGRAY)
    poly([(185, 858), (268, 838), (274, 862), (192, 880)], GRAY)
    arc(232, 872, 52, 200, 340, 9, GRAY)
    # a soft white feather, tickling already tried and abandoned
    rot_ellipse(700, 922, 78, 26, -14, (255, 246, 230), 0.95)
    rot_ellipse(688, 916, 56, 17, -14, WHITE, 0.95)
    bezier((628, 942), (700, 922), (782, 900), 6, (220, 205, 185), 0.95)


def draw_cat():
    # pillow
    ellipse(740, 745, 275, 135, DBLUE)
    ellipse(740, 728, 262, 125, BLUE)
    ellipse(505, 700, 55, 70, BLUE)
    ellipse(972, 700, 52, 68, BLUE)
    for x in (560, 650, 830, 920):
        ellipse(x, 790, 16, 10, DBLUE, 0.55)
    # tail curling out toward the clock, tip flicking lazily
    bezier((540, 690), (430, 700), (415, 600), 52, DORANGE)
    bezier((540, 690), (430, 700), (415, 600), 40, ORANGE)
    ellipse(415, 592, 30, 34, LORANGE)
    # fat body sprawled on its side
    ellipse(725, 640, 255, 148, DORANGE)
    ellipse(725, 632, 248, 142, ORANGE)
    # stripes on the back
    for x, tilt in ((560, -18), (625, -8), (690, 4)):
        rot_ellipse(x, 522, 16, 44, tilt, DORANGE)
    # cream belly
    ellipse(700, 672, 165, 92, (255, 228, 190))
    # hind foot sticking up, toes spread, totally relaxed
    line((585, 600), (520, 505), 58, DORANGE)
    line((585, 600), (520, 505), 46, ORANGE)
    ellipse(512, 492, 44, 36, ORANGE)
    for dx, dy in ((-30, -26), (-8, -36), (16, -32), (34, -18)):
        ellipse(512 + dx, 492 + dy, 13, 16, LORANGE)
        ellipse(512 + dx, 486 + dy, 7, 8, PINK)
    ellipse(512, 500, 20, 15, PINK)
    # blanket draped over the lower body, wavy top edge (clock tugs its corner)
    drape = [(512, 716), (580, 688), (655, 706), (730, 684), (805, 702),
             (880, 690), (908, 716), (896, 796), (830, 822), (720, 812),
             (610, 824), (528, 800), (500, 752)]
    poly(drape, (34, 148, 140))
    poly([(x, y - 10) for x, y in drape[:7]] +
         [(896, 752), (830, 776), (720, 766), (610, 778), (528, 756), (504, 720)], TEAL)
    for x, y in ((600, 762), (695, 752), (790, 760), (855, 745)):
        ellipse(x, y, 21, 13, (86, 205, 192), 0.85)
    # fabric folds + fringe so it reads as a blanket, not a box
    for x in (575, 670, 765, 850):
        bezier((x, 712), (x - 14, 758), (x + 4, 800), 7, (34, 148, 140), 0.8)
    for x in range(545, 885, 34):
        line((x, 818), (x + 6, 838), 6, (86, 205, 192), 0.9)
    # front paw flopped over the blanket, utterly unbothered
    bezier((800, 645), (745, 725), (655, 738), 54, DORANGE)
    bezier((800, 645), (745, 725), (655, 738), 42, ORANGE)
    ellipse(648, 740, 36, 27, LORANGE)
    for dx in (-18, 0, 18):
        line((648 + dx, 726), (648 + dx, 744), 5, DORANGE)
    # head, sunk into the pillow
    hx, hy = 828, 535
    # ears
    poly([(hx - 105, hy - 70), (hx - 88, hy - 165), (hx - 25, hy - 105)], DORANGE)
    poly([(hx + 105, hy - 70), (hx + 88, hy - 165), (hx + 25, hy - 105)], DORANGE)
    poly([(hx - 90, hy - 85), (hx - 82, hy - 140), (hx - 45, hy - 100)], PINK)
    poly([(hx + 90, hy - 85), (hx + 82, hy - 140), (hx + 45, hy - 100)], PINK)
    ellipse(hx, hy, 138, 122, DORANGE)
    ellipse(hx, hy - 6, 132, 116, ORANGE)
    # forehead stripes
    for dx in (-42, 0, 42):
        rot_ellipse(hx + dx, hy - 92, 11, 30, dx // 3, DORANGE)
    # cream muzzle
    ellipse(hx, hy + 52, 78, 52, (255, 228, 190))
    # blissfully shut eyes (happy arcs)
    arc(hx - 58, hy - 18, 30, 15, 165, 11, INK)
    arc(hx + 58, hy - 18, 30, 15, 165, 11, INK)
    # nose + smug little smile
    poly([(hx - 15, hy + 28), (hx + 15, hy + 28), (hx, hy + 46)], (232, 92, 120))
    arc(hx - 20, hy + 44, 21, 20, 150, 8, INK)
    arc(hx + 20, hy + 44, 21, 30, 160, 8, INK)
    # blush
    ellipse(hx - 92, hy + 38, 24, 13, PINK, 0.65)
    ellipse(hx + 92, hy + 38, 24, 13, PINK, 0.65)
    # whiskers, drooping with sleep
    for s in (-1, 1):
        for dy, droop in ((18, 6), (40, 22)):
            bezier((hx + s * 55, hy + dy), (hx + s * 120, hy + dy + droop),
                   (hx + s * 165, hy + dy + droop + 16), 5, WHITE, 0.85)
    # earmuffs: the clock's whole performance bounces off these
    arc(hx, hy - 8, 142, 185, 355, 20, (120, 70, 200))
    ellipse(hx - 138, hy + 6, 42, 56, (120, 70, 200))
    ellipse(hx + 138, hy + 6, 42, 56, (120, 70, 200))
    ellipse(hx - 138, hy + 6, 30, 43, PINK)
    ellipse(hx + 138, hy + 6, 30, 43, PINK)
    ellipse(hx - 138, hy + 6, 15, 24, (255, 178, 200))
    ellipse(hx + 138, hy + 6, 15, 24, (255, 178, 200))
    # sleep bubbles drifting up (no letters, just bubbles)
    for x, y, r in ((905, 360, 20), (948, 298, 30), (972, 218, 42)):
        ellipse(x, y, r, r, (190, 225, 255), 0.5)
        ring(x, y, r, 4, WHITE, 0.75)
        ellipse(x - r * 0.35, y - r * 0.35, r * 0.22, r * 0.22, WHITE, 0.9)


def draw_clock():
    cx, cy = 305, 465
    # running legs (going nowhere, very fast)
    line((cx - 70, cy + 195), (cx - 125, cy + 285), 30, INK)
    line((cx + 75, cy + 195), (cx + 140, cy + 262), 30, INK)
    rot_ellipse(cx - 150, cy + 292, 52, 24, -12, INK)
    rot_ellipse(cx + 168, cy + 268, 52, 24, 14, INK)
    ellipse(cx - 150, cy + 282, 46, 18, (70, 60, 110))
    ellipse(cx + 168, cy + 258, 46, 18, (70, 60, 110))
    # motion lines by the feet
    for x, y in ((cx - 235, cy + 270), (cx - 225, cy + 305)):
        line((x, y), (x + 55, y), 9, WHITE, 0.55)
    # left arm raised high, spoon about to bang the saucepan on the floor
    bezier((cx - 185, cy + 60), (cx - 265, cy + 40), (cx - 240, cy - 60), 34, DRED)
    ellipse(cx - 238, cy - 72, 26, 26, CREAM)                    # hand
    line((cx - 238, cy - 72), (cx - 185, cy - 150), 13, DGRAY)   # spoon handle
    rot_ellipse(cx - 176, cy - 162, 26, 17, -40, GRAY)           # spoon bowl
    # saucepan sitting on the floor, fully in frame, already dented
    px, py = 118, 712
    poly([(px - 82, py), (px + 82, py), (px + 64, py + 88), (px - 64, py + 88)], DGRAY)
    poly([(px - 82, py), (px + 82, py), (px + 76, py + 30), (px - 76, py + 30)], GRAY)
    ellipse(px, py, 82, 18, (210, 218, 235))
    ellipse(px, py, 62, 12, (140, 150, 180))
    line((px + 82, py + 18), (px + 138, py + 6), 15, DGRAY)      # pan handle
    ellipse(px - 30, py + 58, 20, 12, (88, 96, 124))             # dent
    # clang starbursts over the pan
    for x, y, r in ((px - 58, py - 52, 26), (px + 48, py - 62, 20)):
        for ang in range(0, 360, 45):
            t = math.radians(ang)
            line((x + r * 0.45 * math.cos(t), y + r * 0.45 * math.sin(t)),
                 (x + r * math.cos(t), y + r * math.sin(t)), 8, YELLOW)
    # right arm stretched out, tugging the cat's blanket corner
    bezier((cx + 185, cy + 95), (cx + 265, cy + 150), (512, 712), 34, DRED)
    ellipse(518, 714, 27, 24, CREAM)
    for dx, dy in ((-16, -14), (2, -20), (18, -10)):
        ellipse(518 + dx, 714 + dy, 10, 13, CREAM)
    # bells, flying
    line((cx - 120, cy - 175), (cx - 165, cy - 235), 22, DGOLD)
    line((cx + 120, cy - 175), (cx + 175, cy - 225), 22, DGOLD)
    rot_ellipse(cx - 185, cy - 258, 102, 62, -32, DGOLD)
    rot_ellipse(cx - 185, cy - 266, 94, 54, -32, GOLD)
    rot_ellipse(cx + 198, cy - 248, 102, 62, 30, DGOLD)
    rot_ellipse(cx + 198, cy - 256, 94, 54, 30, GOLD)
    ellipse(cx - 215, cy - 285, 34, 16, (255, 226, 140))
    ellipse(cx + 168, cy - 278, 34, 16, (255, 226, 140))
    # bell domes: darker inner bowl + rim so they read as bells, not plates
    rot_ellipse(cx - 172, cy - 240, 66, 34, -32, DGOLD)
    rot_ellipse(cx + 185, cy - 230, 66, 34, 30, DGOLD)
    rot_ellipse(cx - 178, cy - 248, 52, 24, -32, GOLD)
    rot_ellipse(cx + 191, cy - 238, 52, 24, 30, GOLD)
    # hammer blurred between the bells
    line((cx, cy - 205), (cx + 38, cy - 272), 16, DGRAY)
    ellipse(cx + 44, cy - 280, 24, 24, DGRAY)
    arc(cx, cy - 205, 78, -125, -55, 10, WHITE, 0.5)
    # ring arcs flying off the bells
    arc(cx - 185, cy - 262, 128, 150, 235, 13, YELLOW)
    arc(cx - 185, cy - 262, 162, 155, 230, 13, YELLOW, 0.7)
    arc(cx + 198, cy - 252, 128, -55, 30, 13, YELLOW)
    arc(cx + 198, cy - 252, 162, -50, 25, 13, YELLOW, 0.7)
    # body
    ellipse(cx, cy, 212, 218, DRED)
    ellipse(cx, cy - 6, 204, 210, RED)
    ellipse(cx - 120, cy - 120, 62, 40, (255, 130, 120), 0.8)
    # face
    fx, fy = cx + 14, cy - 4
    ellipse(fx, fy, 172, 176, (240, 214, 170))
    ellipse(fx, fy - 4, 164, 168, CREAM)
    # tick marks only -- no numerals anywhere
    for i in range(12):
        t = math.radians(i * 30)
        big = i % 3 == 0
        r1 = 128 if big else 138
        line((fx + r1 * math.sin(t), fy - r1 * math.cos(t)),
             (fx + 152 * math.sin(t), fy - 152 * math.cos(t)),
             13 if big else 8, INK)
    # bulging eyes, staring at the cat
    for ex in (fx - 62, fx + 58):
        ellipse(ex, fy - 78, 40, 46, INK)
        ellipse(ex, fy - 80, 36, 42, WHITE)
        ellipse(ex + 15, fy - 66, 15, 17, INK)
        ellipse(ex + 20, fy - 73, 6, 6, WHITE)
    # desperate angled brows
    line((fx - 102, fy - 140), (fx - 30, fy - 118), 15, INK)
    line((fx + 100, fy - 142), (fx + 30, fy - 118), 15, INK)
    # hands: just past seven, hopelessly late
    line((fx, fy + 6), (fx - 62, fy + 66), 19, INK)
    line((fx, fy + 6), (fx + 26, fy - 96), 14, INK)
    ellipse(fx, fy + 6, 17, 17, DRED)
    # huge screaming mouth
    mx, my = fx + 6, fy + 108
    ellipse(mx, my, 82, 58, INK)
    ellipse(mx, my + 2, 74, 51, (122, 26, 44))
    ellipse(mx, my + 30, 46, 24, (240, 110, 140))       # tongue
    poly([(mx - 62, my - 38), (mx + 62, my - 38), (mx + 52, my - 12),
          (mx - 52, my - 12)], WHITE)                    # teeth
    # sweat drops flying off
    for x, y, s in ((cx - 238, cy - 150, 20), (cx + 245, cy - 120, 17),
                    (cx - 225, cy - 55, 15), (cx + 252, cy - 30, 14)):
        poly([(x, y - s * 1.5), (x - s * 0.75, y + s * 0.4),
              (x + s * 0.75, y + s * 0.4)], (120, 205, 255))
        ellipse(x, y + s * 0.35, s * 0.78, s * 0.78, (120, 205, 255))
        ellipse(x - s * 0.25, y + s * 0.15, s * 0.22, s * 0.22, WHITE, 0.9)
    # sound waves rolling toward the cat...
    for r, a in ((70, 0.95), (118, 0.75), (166, 0.55)):
        arc(cx + 235, cy + 40, r, -42, 42, 15, YELLOW, a)
    # ...and bouncing straight off the earmuff
    for x, y, r in ((668, 468, 24), (648, 545, 18)):
        for ang in range(0, 360, 60):
            t = math.radians(ang)
            line((x + r * 0.45 * math.cos(t), y + r * 0.45 * math.sin(t)),
                 (x + r * math.cos(t), y + r * math.sin(t)), 8, YELLOW)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            o = (y * W + x) * 3
            for ch in range(3):
                s = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * CW + x * SS) * 3 + ch
                    for dx in range(SS):
                        s += canvas[base + dx * 3]
                out[o + ch] = s // (SS * SS)
    return out


def write_png(path, pixels):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += pixels[y * W * 3:(y + 1) * W * 3]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    background()
    draw_cat()
    draw_clock()
    pixels = downsample()
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png("/output/entry.png", pixels)
        print("wrote /output/entry.png", size, "bytes")
    except OSError:
        size = write_png("entry.png", pixels)
        print("wrote entry.png", size, "bytes")


if __name__ == "__main__":
    main()
