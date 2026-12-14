#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot's first sourdough.

Draws one 1024x1024 PNG with the Python standard library only.
The scene is rendered at 2048x2048 and box-downscaled for soft edges.
Deterministic: no random module, clock, or network access.
"""

import math
import os
import struct
import zlib

S = 2                 # supersampling factor
W = 1024 * S
H = 1024 * S

# Warm kitchen palette
WALL_TOP = (250, 231, 199)
WALL_BOT = (238, 196, 150)
FLOOR_TOP = (196, 138, 92)
FLOOR_BOT = (150, 98, 62)
WOOD_DARK = (122, 78, 46)
WOOD = (168, 112, 66)
WOOD_LIGHT = (205, 152, 98)
WINDOW_GLOW = (255, 243, 205)
WINDOW_SKY = (186, 220, 224)
TEAL = (64, 156, 150)
TEAL_DARK = (42, 116, 114)
TEAL_LIGHT = (122, 199, 190)
FACE = (38, 48, 58)
EYE = (255, 196, 86)
CREAM = (252, 244, 226)
APRON = (250, 238, 214)
CRUST = (196, 120, 52)
CRUST_DARK = (150, 84, 36)
CRUST_LIGHT = (232, 168, 92)
SCORE = (250, 228, 182)
FLOUR = (255, 252, 246)
BLUSH = (244, 150, 138)
SACK = (222, 196, 158)
SACK_DARK = (188, 158, 116)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def span(self, y, x0, x1, color, alpha=255):
        """Fill one horizontal span (device pixels)."""
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        base = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            inv = 255 - alpha
            r, g, b = color
            px = self.px
            i = base
            for _ in range(n):
                px[i] = (r * alpha + px[i] * inv) // 255
                px[i + 1] = (g * alpha + px[i + 1] * inv) // 255
                px[i + 2] = (b * alpha + px[i + 2] * inv) // 255
                i += 3

    def vgradient(self, x0, y0, x1, y1, top, bottom):
        """Vertical gradient rectangle (logical coords)."""
        X0, X1 = int(x0 * S), int(x1 * S)
        Y0, Y1 = int(y0 * S), int(y1 * S)
        span_h = max(1, Y1 - Y0)
        for y in range(Y0, Y1 + 1):
            t = (y - Y0) / span_h
            color = tuple(int(top[i] + (bottom[i] - top[i]) * t)
                          for i in range(3))
            self.span(y, X0, X1, color)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        CY, RY = cy * S, ry * S
        y0, y1 = int(CY - RY), int(CY + RY)
        for y in range(y0, y1 + 1):
            t = (y - CY) / RY
            if abs(t) > 1:
                continue
            dx = rx * S * math.sqrt(1 - t * t)
            self.span(y, int(cx * S - dx), int(cx * S + dx), color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, points, color, alpha=255):
        pts = [(x * S, y * S) for x, y in points]
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x_a, y_a = pts[i]
                x_b, y_b = pts[(i + 1) % n]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    xs.append(x_a + (y - y_a) * (x_b - x_a) / (y_b - y_a))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, int(xs[i]), int(xs[i + 1]), color, alpha)

    def rot_ellipse(self, cx, cy, rx, ry, deg, color, alpha=255):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(96):
            t = 2 * math.pi * i / 96
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.polygon(pts, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color, alpha=255):
        X0, X1 = int(x0 * S), int(x1 * S)
        Y0, Y1 = int(y0 * S), int(y1 * S)
        R = r * S
        for y in range(Y0, Y1 + 1):
            inset = 0
            if y < Y0 + R:
                d = (Y0 + R - y) / R
                inset = R * (1 - math.sqrt(max(0.0, 1 - d * d)))
            elif y > Y1 - R:
                d = (y - (Y1 - R)) / R
                inset = R * (1 - math.sqrt(max(0.0, 1 - d * d)))
            self.span(y, int(X0 + inset), int(X1 - inset), color, alpha)

    def thick_line(self, p1, p2, width, color, alpha=255):
        dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        steps = max(2, int(dist / max(1.0, width * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(p1[0] + (p2[0] - p1[0]) * t,
                        p1[1] + (p2[1] - p1[1]) * t,
                        width / 2, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=255):
        steps = max(8, int(abs(a1 - a0) * r / max(1.0, width * 0.35)))
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(t), cy + r * math.sin(t),
                        width / 2, color, alpha)

    def soft_shadow(self, cx, cy, rx, ry, strength=90):
        for i, scale in enumerate((1.0, 0.78, 0.55)):
            self.ellipse(cx, cy, rx * scale, ry * scale, (90, 55, 30),
                         strength // (i + 2) + 18)


class Lcg:
    """Tiny deterministic pseudo-random source (fixed seed)."""
    def __init__(self, seed):
        self.state = seed

    def next(self):
        self.state = (self.state * 1103515245 + 12345) & 0x7FFFFFFF
        return self.state / 0x7FFFFFFF


def draw_kitchen(c):
    c.vgradient(0, 0, 1024, 790, WALL_TOP, WALL_BOT)
    # Floor with plank seams
    c.vgradient(0, 790, 1024, 1024, FLOOR_TOP, FLOOR_BOT)
    for i, y in enumerate((838, 892, 952)):
        c.thick_line((0, y), (1024, y), 3, WOOD_DARK, 90)
    for x in (140, 420, 700, 930):
        c.thick_line((x, 952), (x - 30, 1024), 3, WOOD_DARK, 60)
    c.thick_line((0, 790), (1024, 790), 6, WOOD_DARK, 120)

    # Window, upper left, with warm light spilling in
    c.rrect(78, 96, 352, 452, 26, WOOD)
    c.rrect(96, 114, 334, 434, 18, WINDOW_SKY)
    c.vgradient(96, 114, 334, 434, (255, 246, 214), (190, 224, 222))
    c.circle(268, 186, 46, (255, 224, 140))
    c.circle(268, 186, 34, (255, 238, 176))
    c.ellipse(170, 210, 62, 24, FLOUR, 170)
    c.ellipse(215, 196, 44, 20, FLOUR, 170)
    c.thick_line((215, 114), (215, 434), 12, WOOD)
    c.thick_line((96, 274), (334, 274), 12, WOOD)
    c.rrect(64, 442, 366, 468, 10, WOOD_LIGHT)
    # Plant on the sill
    c.polygon([(150, 442), (196, 442), (188, 402), (158, 402)],
              (190, 96, 64))
    for dx, dy, r in ((-24, -34, 20), (0, -48, 24), (26, -32, 19),
                      (-8, -26, 17), (14, -22, 15)):
        c.circle(173 + dx, 402 + dy, r, (92, 158, 96))
    c.circle(165, 356, 12, (122, 186, 116))
    # Light beam
    c.polygon([(110, 452), (352, 452), (640, 800), (300, 800)],
              (255, 236, 180), 42)

    # Shelf with jars, upper right
    c.rrect(688, 238, 964, 258, 8, WOOD)
    c.polygon([(716, 258), (740, 258), (716, 292)], WOOD_DARK)
    c.polygon([(936, 258), (912, 258), (936, 292)], WOOD_DARK)
    jar_specs = [(716, 150, 58, 88, (238, 206, 150)),
                 (792, 132, 64, 106, (214, 150, 104)),
                 (874, 158, 56, 80, (168, 196, 170))]
    for x, y, w, h, fill in jar_specs:
        c.rrect(x, y, x + w, y + h, 12, (250, 240, 222), 200)
        c.rrect(x + 5, y + h * 0.38, x + w - 5, y + h - 5, 9, fill)
        c.rrect(x - 3, y - 12, x + w + 3, y + 4, 6, WOOD_DARK)
        c.rrect(x + 9, y + 12, x + 19, y + h - 16, 5, FLOUR, 110)
    # Hanging utensils under the shelf (kept clear of the loaf)
    for x, kind in ((872, "spoon"), (928, "spatula")):
        c.thick_line((x, 292), (x, 330), 5, WOOD_DARK)
        if kind == "spoon":
            c.thick_line((x, 330), (x, 386), 7, WOOD_LIGHT)
            c.ellipse(x, 408, 17, 24, WOOD_LIGHT)
            c.ellipse(x, 406, 11, 17, WOOD)
        elif kind == "whisk":
            c.thick_line((x, 330), (x, 362), 9, TEAL_DARK)
            for off in (-16, -6, 6, 16):
                c.arc(x + off * 0.4, 398, 20, math.pi * 0.15,
                      math.pi * 0.85, 3, (170, 170, 170))
                c.thick_line((x, 362), (x + off, 402), 3, (170, 170, 170))
        else:
            c.thick_line((x, 330), (x, 384), 8, WOOD_LIGHT)
            c.rrect(x - 18, 384, x + 18, 430, 8, (206, 120, 84))


def draw_rug(c):
    # Braided oval rug under the robot for extra kitchen warmth
    c.ellipse(512, 940, 330, 62, (178, 96, 70))
    c.ellipse(512, 940, 292, 50, (206, 130, 92))
    c.ellipse(512, 940, 248, 40, (226, 166, 116))
    c.ellipse(512, 940, 198, 30, (206, 130, 92))


def draw_flour_sack(c):
    # Tipped-over flour sack at the robot's feet, spilling a white pile
    c.soft_shadow(196, 918, 130, 26, 70)
    c.ellipse(238, 906, 118, 30, FLOUR, 235)
    c.ellipse(196, 892, 84, 28, FLOUR)
    c.ellipse(160, 878, 52, 22, FLOUR)
    # Sack body slumped and leaning, mouth open toward the pile
    c.polygon([(92, 898), (100, 800), (122, 748), (168, 726), (222, 748),
               (250, 812), (242, 898)], SACK)
    c.ellipse(172, 812, 76, 88, SACK)
    c.ellipse(140, 790, 40, 62, (232, 210, 176), 160)
    # Folded-down cuff around the open mouth
    c.polygon([(122, 748), (168, 726), (222, 748), (232, 786),
               (196, 800), (140, 788), (116, 776)], SACK_DARK)
    c.ellipse(176, 762, 50, 22, (120, 92, 60))
    c.ellipse(176, 758, 42, 17, FLOUR)
    c.ellipse(196, 750, 20, 10, FLOUR)
    # Stitched patch on the front (no text) and a flour smear
    c.rrect(132, 820, 192, 864, 10, (212, 182, 138))
    c.thick_line((132, 830), (192, 830), 3, SACK_DARK, 110)
    c.thick_line((132, 854), (192, 854), 3, SACK_DARK, 110)
    c.ellipse(214, 830, 26, 16, FLOUR, 150)
    # Soft slumped base so the sack sits, not stands like a box
    c.ellipse(168, 890, 78, 20, SACK)
    c.ellipse(168, 886, 64, 15, (230, 206, 170), 150)
    # Spilled trail toward the robot
    rng = Lcg(12345)
    for _ in range(46):
        x = 250 + rng.next() * 300
        y = 884 + rng.next() * 66
        c.ellipse(x, y, 4 + rng.next() * 13, 2 + rng.next() * 5, FLOUR,
                  120 + int(rng.next() * 110))


def draw_robot_body(c):
    # Feet
    c.soft_shadow(512, 946, 220, 34, 110)
    c.rrect(404, 902, 492, 944, 20, TEAL_DARK)
    c.rrect(532, 902, 620, 944, 20, TEAL_DARK)
    c.rrect(404, 902, 492, 920, 9, TEAL)
    c.rrect(532, 902, 620, 920, 9, TEAL)

    # Body: plump rounded torso
    c.rrect(378, 682, 646, 918, 86, TEAL_DARK)
    c.rrect(378, 682, 630, 902, 80, TEAL)
    c.ellipse(448, 742, 52, 84, TEAL_LIGHT, 120)
    # Belly light
    c.circle(512, 716, 15, EYE)
    c.circle(512, 716, 9, (255, 226, 150))

    # Apron with straps, pocket and flour handprints
    c.polygon([(446, 724), (578, 724), (606, 896), (418, 896)], APRON)
    c.polygon([(446, 724), (578, 724), (586, 776), (438, 776)],
              (244, 228, 198))
    c.thick_line((462, 724), (486, 682), 13, APRON)
    c.thick_line((562, 724), (538, 682), 13, APRON)
    c.rrect(472, 822, 552, 878, 12, (240, 222, 190))
    c.thick_line((472, 822), (552, 822), 4, SACK_DARK, 160)
    rng = Lcg(777)
    for _ in range(18):
        x = 436 + rng.next() * 152
        y = 742 + rng.next() * 142
        c.ellipse(x, y, 4 + rng.next() * 13, 3 + rng.next() * 8, FLOUR,
                  80 + int(rng.next() * 90))
    c.ellipse(478, 792, 16, 21, FLOUR, 150)   # handprint-ish smear
    c.ellipse(548, 812, 13, 17, FLOUR, 135)


def draw_arms(c):
    # Arms raised unevenly to hold the tilted board (left high, right low)
    # Left arm
    c.thick_line((396, 730), (318, 596), 44, TEAL_DARK)
    c.thick_line((396, 730), (318, 596), 34, TEAL)
    c.thick_line((318, 596), (292, 462), 40, TEAL_DARK)
    c.thick_line((318, 596), (292, 462), 30, TEAL)
    c.circle(318, 596, 27, TEAL_DARK)
    c.circle(318, 596, 18, TEAL_LIGHT)
    # Right arm, stretched lower and longer — the comedic compensation
    c.thick_line((628, 730), (712, 618), 44, TEAL_DARK)
    c.thick_line((628, 730), (712, 618), 34, TEAL)
    c.thick_line((712, 618), (742, 508), 40, TEAL_DARK)
    c.thick_line((712, 618), (742, 508), 30, TEAL)
    c.circle(712, 618, 27, TEAL_DARK)
    c.circle(712, 618, 18, TEAL_LIGHT)
    # Shoulder caps
    c.circle(396, 730, 34, TEAL_DARK)
    c.circle(628, 730, 34, TEAL_DARK)
    c.circle(388, 720, 14, TEAL_LIGHT, 170)
    c.circle(620, 720, 14, TEAL_LIGHT, 170)


def draw_head(c):
    # Antenna with a glowing tip, dusted with flour
    c.thick_line((512, 486), (512, 438), 10, TEAL_DARK)
    c.circle(512, 428, 17, EYE)
    c.circle(512, 428, 10, (255, 230, 160))
    c.ellipse(503, 419, 9, 6, FLOUR, 200)
    # Ear knobs
    c.rrect(332, 566, 372, 634, 16, TEAL_DARK)
    c.rrect(652, 566, 692, 634, 16, TEAL_DARK)
    c.circle(352, 600, 13, EYE)
    c.circle(672, 600, 13, EYE)
    # Head shell
    c.rrect(356, 478, 668, 714, 92, TEAL_DARK)
    c.rrect(356, 478, 652, 700, 86, TEAL)
    c.ellipse(428, 540, 46, 66, TEAL_LIGHT, 130)
    # Face screen
    c.rrect(392, 516, 632, 678, 66, FACE)
    c.rrect(392, 516, 632, 596, 66, (52, 66, 78), 160)
    # Flour dusted across the forehead and one cheek of the shell
    c.ellipse(448, 504, 38, 14, FLOUR, 165)
    c.ellipse(522, 496, 30, 11, FLOUR, 145)
    c.ellipse(584, 508, 21, 9, FLOUR, 130)
    c.ellipse(410, 526, 15, 10, FLOUR, 120)
    c.ellipse(622, 662, 26, 15, FLOUR, 120)
    c.ellipse(402, 644, 18, 26, FLOUR, 105)
    # Left eye: round, sparkling with pride
    c.circle(462, 588, 30, EYE, 70)          # glow halo
    c.circle(462, 588, 21, EYE)
    c.circle(455, 580, 7, FLOUR)
    # Right eye: squeezed shut in a proud squint (happy arc)
    c.arc(566, 596, 26, math.pi * 1.12, math.pi * 1.88, 13, EYE, 80)
    c.arc(566, 596, 26, math.pi * 1.12, math.pi * 1.88, 9, EYE)
    # Raised brow over the squint, relaxed brow over the round eye
    c.arc(566, 556, 30, math.pi * 1.15, math.pi * 1.7, 7, TEAL_LIGHT)
    c.arc(462, 562, 30, math.pi * 1.2, math.pi * 1.75, 7, TEAL_LIGHT)
    # Small satisfied smile, slightly smug and off-centre
    c.arc(518, 622, 24, math.pi * 0.18, math.pi * 0.78, 8, EYE)
    # Blush
    c.ellipse(428, 632, 24, 13, BLUSH, 150)
    c.ellipse(600, 632, 24, 13, BLUSH, 150)
    # A smudge of flour on the face screen itself
    c.ellipse(598, 550, 22, 11, FLOUR, 95)
    c.ellipse(432, 662, 16, 8, FLOUR, 80)


def draw_board_and_loaf(c):
    # Board tilted clockwise: left end high, right end dipping.
    # Drawn as a rotated rounded plank with a handle hole.
    ang = math.radians(8)
    ca, sa = math.cos(ang), math.sin(ang)
    cx, cy, half_l, half_t = 512, 446, 336, 17

    def rot(x, y):
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)

    c.polygon([rot(-half_l, -half_t + 8), rot(half_l, -half_t + 8),
               rot(half_l, half_t + 8), rot(-half_l, half_t + 8)],
              WOOD_DARK)
    c.polygon([rot(-half_l, -half_t), rot(half_l, -half_t),
               rot(half_l, half_t), rot(-half_l, half_t)], WOOD_LIGHT)
    for off in (-8, 2, 11):
        c.thick_line(rot(-half_l + 18, off), rot(half_l - 18, off), 3,
                     WOOD, 130)
    hx, hy = rot(-half_l + 42, 0)
    c.circle(hx, hy, 9, WOOD_DARK)
    c.circle(hx, hy, 5, WALL_BOT)
    # Flour dusting on the board
    for lx in (-240, -120, 60, 210, 300):
        x, y = rot(lx, -half_t + 3)
        c.ellipse(x, y, 34, 7, FLOUR, 170)

    # The loaf: huge, lopsided, sliding toward the low (right) end.
    # Shadow it casts on the board first.
    sx, sy = rot(40, -half_t - 4)
    c.rot_ellipse(sx, sy, 252, 26, 8, (90, 55, 30), 90)

    loaf_cx, loaf_cy, tilt = 548, 296, 11
    # Darker underside peeking out below/right for roundness
    c.rot_ellipse(loaf_cx + 10, loaf_cy + 22, 272, 158, tilt, CRUST_DARK)
    # Main crust
    c.rot_ellipse(loaf_cx, loaf_cy, 276, 162, tilt, CRUST)
    # Lopsided bulge: extra mass slumping on the low side
    c.rot_ellipse(loaf_cx + 196, loaf_cy + 52, 118, 104, tilt, CRUST)
    c.rot_ellipse(loaf_cx + 210, loaf_cy + 84, 92, 62, tilt, CRUST_DARK, 70)
    # Golden top light
    c.rot_ellipse(loaf_cx - 42, loaf_cy - 58, 208, 104, tilt, CRUST_LIGHT,
                  190)
    c.rot_ellipse(loaf_cx - 84, loaf_cy - 86, 128, 62, tilt,
                  (244, 196, 122), 170)
    # Scoring: one long curved slash with a raised "ear", plus two
    # shorter companion cuts — the classic sourdough signature.
    a = math.radians(tilt)

    def loaf_pt(ex, ey):
        return (loaf_cx + ex * math.cos(a) - ey * math.sin(a),
                loaf_cy + ex * math.sin(a) + ey * math.cos(a))

    def slash(ex0, ex1, ey, bow, width):
        # Tapered leaf-shaped cut: narrow at both ends, open in the middle.
        pts = []
        for i in range(25):
            t = i / 24
            ex = ex0 + (ex1 - ex0) * t
            pts.append((loaf_pt(ex, ey - bow * math.sin(math.pi * t)),
                        0.25 + 0.75 * math.sin(math.pi * t)))
        for (p, wp), (q, wq) in zip(pts, pts[1:]):
            w = width * (wp + wq) / 2
            c.thick_line((p[0], p[1] + w * 0.45), (q[0], q[1] + w * 0.45),
                         w, CRUST_DARK, 140)
        for (p, wp), (q, wq) in zip(pts, pts[1:]):
            c.thick_line(p, q, width * (wp + wq) / 2, SCORE)
        for (p, wp), (q, wq) in zip(pts[3:-3], pts[4:-2]):
            w = width * (wp + wq) / 2
            c.thick_line((p[0], p[1] - w * 0.2), (q[0], q[1] - w * 0.2),
                         w * 0.4, FLOUR, 210)

    slash(-196, 150, -52, 34, 27)     # main ear slash
    slash(-150, 6, 26, 22, 19)        # companion cut
    slash(52, 196, 44, 16, 16)        # short cut on the slumping side
    # Crust speckle texture (deterministic)
    rng = Lcg(424242)
    ca2, sa2 = math.cos(a), math.sin(a)
    for _ in range(170):
        ex = (rng.next() * 2 - 1) * 258
        ey = (rng.next() * 2 - 1) * 146
        if (ex / 258) ** 2 + (ey / 146) ** 2 > 0.92:
            continue
        x = loaf_cx + ex * ca2 - ey * sa2
        y = loaf_cy + ex * sa2 + ey * ca2
        tone = CRUST_DARK if rng.next() < 0.55 else CRUST_LIGHT
        c.ellipse(x, y, 4 + rng.next() * 10, 3 + rng.next() * 5, tone, 62)
    # A dusting of flour still clinging to the crust
    for ex, ey, rx in ((-190, -40, 44), (-60, 58, 36), (150, -84, 40),
                       (226, 26, 30)):
        x = loaf_cx + ex * ca2 - ey * sa2
        y = loaf_cy + ex * sa2 + ey * ca2
        c.ellipse(x, y, rx, rx * 0.42, FLOUR, 120)

    # Hands gripping under the board (drawn over board edge, under loaf)
    for hx2, hy2 in ((292, 458), (742, 510)):
        c.circle(hx2, hy2, 30, TEAL_DARK)
        c.circle(hx2, hy2 - 4, 23, TEAL)
        for f in (-16, 0, 16):
            c.thick_line((hx2 + f, hy2 - 14), (hx2 + f, hy2 - 34), 11,
                         TEAL)
        c.ellipse(hx2 - 6, hy2 - 12, 15, 9, FLOUR, 180)


def draw_dust_clouds(c):
    # Irregular flour-dust puffs drifting around the triumph: many small
    # overlapping low-alpha blobs, so they read as dust, not bubbles.
    rng = Lcg(20261214)
    puffs = [(238, 330, 30), (812, 356, 26), (352, 436, 18),
             (700, 452, 15), (196, 476, 17), (856, 478, 19),
             (300, 540, 14), (736, 548, 14)]
    for x, y, r in puffs:
        for _ in range(14):
            ox = (rng.next() * 2 - 1) * r
            oy = (rng.next() * 2 - 1) * r * 0.55
            c.circle(x + ox, y + oy, r * (0.22 + rng.next() * 0.3),
                     FLOUR, 34 + int(rng.next() * 30))
    # Loose flour motes hanging in the warm light
    for _ in range(60):
        x = 150 + rng.next() * 724
        y = 120 + rng.next() * 620
        c.circle(x, y, 1.6 + rng.next() * 2.6, FLOUR,
                 70 + int(rng.next() * 90))
    # Gentle steam curls rising off the fresh loaf
    for sx, phase in ((420, 0.0), (560, 1.7), (688, 3.4)):
        pts = []
        for i in range(21):
            t = i / 20
            pts.append((sx + 22 * math.sin(phase + t * 4.2) * (0.4 + t),
                        150 - t * 92))
        for p, q in zip(pts, pts[1:]):
            c.thick_line(p, q, 9, FLOUR, 52)
    # Four-point sparkles of pride near the loaf
    for x, y, r in ((206, 196, 17), (852, 196, 20), (792, 112, 13)):
        w = r * 0.26
        c.polygon([(x, y - r), (x + w, y - w), (x + r, y), (x + w, y + w),
                   (x, y + r), (x - w, y + w), (x - r, y), (x - w, y - w)],
                  (255, 214, 110), 225)
        c.circle(x, y, 4, (255, 240, 190))


def render():
    c = Canvas()
    draw_kitchen(c)
    draw_rug(c)
    draw_flour_sack(c)
    draw_arms(c)
    draw_robot_body(c)
    draw_head(c)
    draw_board_and_loaf(c)
    draw_dust_clouds(c)
    return downscale(c.px)


def downscale(px):
    """Box-downscale the 2048x2048 buffer to 1024x1024."""
    out = bytearray(1024 * 1024 * 3)
    row = W * 3
    oi = 0
    for y in range(1024):
        base = (2 * y) * row
        for x in range(1024):
            i = base + x * 6
            j = i + row
            out[oi] = (px[i] + px[i + 3] + px[j] + px[j + 3]) >> 2
            out[oi + 1] = (px[i + 1] + px[i + 4] + px[j + 1] + px[j + 4]) >> 2
            out[oi + 2] = (px[i + 2] + px[i + 5] + px[j + 2] + px[j + 5]) >> 2
            oi += 3
    return out


def encode_png(rgb):
    raw = bytearray()
    stride = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    png = encode_png(render())
    targets = []
    try:
        os.makedirs("/output", exist_ok=True)
        targets.append("/output/entry.png")
    except OSError:
        pass
    here = os.path.dirname(os.path.abspath(__file__))
    targets.append(os.path.join(here, "entry.png"))
    written = []
    for path in targets:
        try:
            with open(path, "wb") as fh:
                fh.write(png)
            written.append(path)
        except OSError:
            pass
    if not written:
        raise SystemExit("could not write entry.png anywhere")
    print("wrote %s (%d bytes, 1024x1024)" % (", ".join(written), len(png)))


if __name__ == "__main__":
    main()
