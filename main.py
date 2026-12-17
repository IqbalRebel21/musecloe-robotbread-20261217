#!/usr/bin/env python3
"""Proud Little Baker — a tiny flour-dusted kitchen robot holding a
hilariously lopsided sourdough loaf overhead. Drawn procedurally with PIL
at 2x and downsampled to a 1024x1024 PNG for /output/entry.png.
One clean comic idea: the loaf is bigger than the robot, and he could
not be prouder."""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

S = 2                 # supersample factor
W = H = 1024
rng = random.Random(20261217)

INK = (59, 42, 32)        # warm dark outline
CREAM = (255, 243, 222)
TEAL_D = (23, 84, 82)
TEAL = (38, 128, 122)
TEAL_L = (94, 184, 170)
MINT = (168, 224, 205)
CORAL = (238, 108, 82)
CORAL_D = (205, 76, 58)
GOLD = (232, 160, 76)
GOLD_D = (190, 112, 44)
GOLD_L = (250, 205, 130)
BREAD = (222, 146, 66)
BREAD_D = (168, 96, 38)
WOOD = (150, 96, 58)
WOOD_D = (116, 70, 40)
FLOUR = (255, 252, 244)


def sc(v):
    return v * S


def box(x0, y0, x1, y1, dy=0):
    return [sc(x0), sc(y0 + dy), sc(x1), sc(y1 + dy)]


def pts(seq, dy=0):
    return [(sc(x), sc(y + dy)) for x, y in seq]


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, H * S), TEAL_D)
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.dy = 0          # vertical offset for a whole layer (the loaf)

    def refresh(self):
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def rr(self, x0, y0, x1, y1, r, fill, outline=None, width=0):
        self.d.rounded_rectangle(box(x0, y0, x1, y1, self.dy), radius=sc(r),
                                 fill=fill, outline=outline,
                                 width=sc(width) if width else 1)

    def ell(self, x0, y0, x1, y1, fill, outline=None, width=0):
        self.d.ellipse(box(x0, y0, x1, y1, self.dy), fill=fill,
                       outline=outline, width=sc(width) if width else 1)

    def circ(self, cx, cy, r, fill, outline=None, width=0):
        self.ell(cx - r, cy - r, cx + r, cy + r, fill, outline, width)

    def poly(self, seq, fill, outline=None, width=0, joint="curve"):
        self.d.polygon(pts(seq, self.dy), fill=fill)
        if outline and width:
            self.d.line(pts(seq, self.dy) + [pts(seq, self.dy)[0]],
                        fill=outline, width=sc(width), joint=joint)

    def line(self, seq, fill, width=4, joint="curve"):
        self.d.line(pts(seq, self.dy), fill=fill, width=sc(width),
                    joint=joint)
        for x, y in (seq[0], seq[-1]):
            self.circ(x, y, width / 2, fill)

    def arc(self, x0, y0, x1, y1, a0, a1, fill, width=4):
        self.d.arc(box(x0, y0, x1, y1, self.dy), a0, a1, fill=fill,
                   width=sc(width))

    def pieslice(self, x0, y0, x1, y1, a0, a1, fill):
        self.d.pieslice(box(x0, y0, x1, y1, self.dy), a0, a1, fill=fill)

    def blob(self, cx, cy, r, fill, wobble=0.35, n=14, seed=1):
        r2 = random.Random(seed)
        seq = []
        for i in range(n):
            a = 2 * math.pi * i / n
            rr_ = r * (1 + r2.uniform(-wobble, wobble))
            seq.append((cx + rr_ * math.cos(a), cy + rr_ * 0.78 * math.sin(a)))
        self.poly(seq, fill)

    def paste_blur(self, draw_fn, blur):
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        sub = Canvas.__new__(Canvas)
        sub.img = layer
        sub.d = ImageDraw.Draw(layer, "RGBA")
        sub.dy = self.dy
        draw_fn(sub)
        layer = layer.filter(ImageFilter.GaussianBlur(sc(blur)))
        self.img.paste(Image.alpha_composite(
            self.img.convert("RGBA"), layer).convert("RGB"), (0, 0))
        self.refresh()


def bezier(p0, p1, p2, p3, n=28):
    out = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        out.append((x, y))
    return out


def heart(c, cx, cy, s, fill):
    seq = []
    for i in range(41):
        t = 2 * math.pi * i / 40
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        seq.append((cx + x * s / 16, cy - y * s / 16))
    c.poly(seq, fill)


def draw_background(c):
    # warm teal wall, lighter toward the middle (stage light)
    for y in range(H):
        t = y / H
        col = tuple(int(TEAL_D[i] + (TEAL[i] - TEAL_D[i]) * (1 - t) * 0.85)
                    for i in range(3))
        c.d.line([(0, sc(y)), (sc(W), sc(y))], fill=col, width=sc(1))
    # soft halo behind the hero
    c.paste_blur(lambda s: s.ell(150, 40, 880, 800, (255, 214, 150, 105)), 60)
    # wall tiles, subtle
    for x in range(0, W + 1, 128):
        c.line([(x, 0), (x, 828)], (255, 255, 255, 26), 3)
    for y in range(0, 829, 128):
        c.line([(0, y), (W, y)], (255, 255, 255, 26), 3)
    for i in range(28):  # tiny tile sparkles
        x, y = rng.uniform(20, 1000), rng.uniform(20, 790)
        c.circ(x, y, rng.uniform(2, 4), (255, 255, 255, 40))

    # bunting across the top corners
    cols = [CORAL, GOLD_L, MINT, (250, 240, 210)]
    for side, (x0, x1) in enumerate([(0, 330), (694, 1024)]):
        curve = bezier((x0, 6), (x0 + (x1 - x0) * 0.3, 86),
                       (x0 + (x1 - x0) * 0.7, 86), (x1, 6), 40)
        c.line(curve, (255, 240, 210, 200), 3)
        for i in range(5):
            t = 0.08 + i * 0.21
            idx = int(t * 40)
            x, y = curve[idx]
            c.poly([(x - 26, y), (x + 26, y), (x, y + 52)],
                   cols[(i + side) % 4], INK, 3)

    # shelf with jars, top-left
    c.rr(36, 238, 252, 256, 8, WOOD, INK, 4)
    jars = [(58, 168, 104, 238, CORAL), (116, 148, 168, 238, GOLD),
            (180, 178, 228, 238, MINT)]
    for x0, y0, x1, y1, col in jars:
        c.rr(x0, y0, x1, y1, 12, (255, 248, 232), INK, 4)
        c.rr(x0 + 6, y0 + 34, x1 - 6, y1 - 8, 8, col)
        c.rr(x0 - 3, y0 - 14, x1 + 3, y0 + 4, 6, WOOD_D, INK, 3)
        c.ell(x0 + 10, y0 + 40, x0 + 22, y1 - 16, (255, 255, 255, 110))

    # arched window, top-right, morning sun
    c.rr(806, 108, 986, 348, 84, (255, 238, 196), INK, 6)
    c.rr(826, 128, 966, 328, 70, (174, 224, 228))
    c.circ(922, 188, 34, (255, 214, 92))
    c.circ(922, 188, 46, (255, 214, 92, 70))
    c.ell(838, 238, 920, 272, (255, 255, 255, 220))
    c.ell(880, 258, 968, 292, (255, 255, 255, 200))
    c.line([(896, 128), (896, 328)], INK, 5)
    c.line([(826, 236), (966, 236)], INK, 5)
    c.rr(792, 340, 1000, 360, 8, WOOD, INK, 4)
    # little plant on the sill
    c.poly([(838, 340), (884, 340), (876, 306), (846, 306)], CORAL, INK, 4)
    for dx, dy in [(-16, -34), (0, -46), (16, -34), (-8, -24), (10, -26)]:
        c.ell(861 + dx - 11, 306 + dy, 861 + dx + 11, 306 + dy + 30,
              (74, 160, 92), INK, 3)

    # hanging utensils, left wall
    c.line([(66, 330), (66, 392)], INK, 5)
    c.ell(44, 388, 88, 452, (214, 220, 224), INK, 4)          # ladle bowl
    c.ell(54, 398, 78, 438, (160, 172, 180))
    c.line([(138, 330), (138, 400)], INK, 5)
    c.rr(116, 398, 160, 470, 16, GOLD, INK, 4)                # spatula
    c.line([(206, 330), (206, 448)], INK, 5)
    # oven mitt hanging on the hook, clear of the board
    c.rr(178, 446, 234, 530, 26, CORAL, INK, 5)
    c.ell(216, 480, 252, 522, CORAL, INK, 5)                   # thumb
    c.rr(178, 446, 234, 474, 12, (255, 244, 224), INK, 4)      # cuff
    heart(c, 206, 502, 15, (255, 244, 224))

    # oven with a warm glow, right side behind the counter
    c.rr(812, 520, 1004, 838, 22, (66, 74, 84), INK, 6)
    c.rr(834, 560, 982, 720, 16, (44, 34, 34), INK, 4)
    c.paste_blur(lambda s: s.ell(852, 584, 966, 706, (255, 150, 60, 150)), 18)
    # a second little loaf baking inside, silhouetted in the glow
    c.ell(862, 636, 956, 700, (120, 62, 30))
    c.arc(884, 640, 934, 682, 200, 340, (255, 220, 150), 6)
    c.line([(848, 700), (970, 700)], (90, 96, 104), 6)
    for i, x in enumerate((850, 896, 942)):
        c.circ(x, 540, 11, CORAL if i == 1 else (214, 220, 224), INK, 3)
    c.line([(834, 748), (982, 748)], (214, 220, 224), 7)

    # wooden counter the tiny robot stands on
    c.rr(-10, 826, 1034, 1034, 6, WOOD, INK, 5)
    c.rr(-10, 826, 1034, 862, 6, (176, 118, 72))
    for y in (892, 936, 980):
        c.line([(0, y), (W, y)], (WOOD_D[0], WOOD_D[1], WOOD_D[2], 160), 4)
    for i in range(16):  # grain
        x, y = rng.uniform(0, 980), rng.uniform(872, 1006)
        c.arc(x, y, x + rng.uniform(40, 90), y + 14, 180, 360,
              (WOOD_D[0], WOOD_D[1], WOOD_D[2], 110), 3)
    # soft contact strip where wall meets counter
    c.line([(0, 830), (W, 830)], (40, 22, 12, 90), 6)


def draw_props(c):
    # tipped flour sack, bottom-left, spilling
    c.paste_blur(lambda s: s.ell(30, 876, 300, 952, (40, 22, 12, 90)), 12)
    sack = []
    sack += bezier((58, 946), (40, 884), (52, 836), (96, 816))
    sack += bezier((96, 816), (140, 798), (196, 800), (222, 838))
    sack += bezier((222, 838), (244, 884), (240, 920), (236, 946))
    sack += [(58, 946)]
    c.poly(sack, (244, 230, 198), INK, 6)
    # open sack mouth with a mound of flour inside
    c.ell(82, 788, 218, 844, (196, 172, 128), INK, 5)
    c.ell(96, 796, 204, 836, FLOUR)
    c.blob(150, 806, 30, FLOUR, wobble=0.14, seed=5)
    c.ell(102, 856, 198, 928, (255, 248, 232), INK, 3)
    # wheat sprig on the label instead of a heart
    c.line([(150, 916), (150, 868)], GOLD_D, 5)
    for i, dy in enumerate((0, 14, 28)):
        c.ell(128, 866 + dy, 150, 888 + dy, GOLD, INK, 3)
        c.ell(150, 866 + dy, 172, 888 + dy, GOLD, INK, 3)
    c.blob(246, 946, 38, FLOUR, wobble=0.2, seed=7)
    c.blob(292, 962, 24, FLOUR, wobble=0.2, seed=8)
    for i in range(26):
        c.circ(rng.uniform(196, 360), rng.uniform(896, 982),
               rng.uniform(2, 6), FLOUR)

    # mixing bowl with eggs, bottom-right
    c.paste_blur(lambda s: s.ell(726, 900, 1006, 966, (40, 22, 12, 90)), 12)
    c.pieslice(744, 812, 988, 964, 0, 180, CORAL)
    c.arc(744, 812, 988, 964, 0, 180, INK, 6)
    c.ell(744, 856, 988, 916, (255, 244, 224), INK, 5)
    c.ell(766, 864, 966, 908, (250, 224, 168))
    for cx, cy in [(812, 884), (866, 874), (920, 886)]:
        c.ell(cx - 24, cy - 18, cx + 24, cy + 20, (255, 252, 246), INK, 3)
        c.circ(cx, cy + 2, 11, (248, 172, 52))
    c.line([(920, 862), (986, 786)], WOOD_D, 13)   # spoon handle
    c.ell(966, 752, 1006, 800, WOOD, INK, 4)

    # rolling pin lying on the counter in front, floury
    c.paste_blur(lambda s: s.ell(300, 946, 640, 986, (40, 22, 12, 80)), 10)
    c.line([(356, 956), (584, 956)], INK, 44)
    c.line([(356, 956), (584, 956)], (226, 186, 132), 36)
    c.line([(356, 944), (584, 944)], (244, 210, 160), 10)
    c.line([(306, 956), (358, 956)], CORAL_D, 18)
    c.line([(582, 956), (634, 956)], CORAL_D, 18)
    c.circ(306, 956, 12, CORAL, INK, 4)
    c.circ(634, 956, 12, CORAL, INK, 4)
    c.blob(452, 948, 22, (FLOUR[0], FLOUR[1], FLOUR[2], 210), wobble=0.2,
           seed=11)
    c.blob(540, 960, 16, (FLOUR[0], FLOUR[1], FLOUR[2], 190), wobble=0.2,
           seed=12)


def draw_loaf(c):
    """The star: a sourdough bigger than the robot, hilariously lopsided —
    squashed flat on the left, one huge drooping dome on the right."""
    c.dy = -46        # lifted high so his squashed chef hat shows below
    # wooden board / tray held overhead
    c.paste_blur(lambda s: s.ell(196, 392, 836, 448, (40, 22, 12, 110)), 14)
    c.rr(206, 372, 804, 414, 20, WOOD, INK, 6)
    c.rr(206, 372, 804, 392, 18, (176, 118, 72))
    for x in (300, 470, 640):
        c.line([(x, 380), (x + 60, 380)], (WOOD_D[0], WOOD_D[1], WOOD_D[2], 150), 4)
    c.circ(238, 393, 9, WOOD_D)
    c.circ(772, 393, 9, WOOD_D)

    # loaf body: flat squashed left, giant bulging right dome drooping over
    body = []
    body += bezier((252, 374), (238, 316), (268, 282), (330, 272))     # squashed left
    body += bezier((330, 272), (392, 262), (430, 236), (478, 200))     # rising slope
    body += bezier((478, 200), (548, 140), (664, 118), (744, 168))     # huge dome
    body += bezier((744, 168), (826, 218), (838, 320), (792, 372))     # drooping right
    body += [(252, 374)]
    c.poly(body, BREAD, INK, 7)

    # crust shading: darker base, golden top light
    base = []
    base += bezier((252, 374), (420, 398), (640, 398), (792, 372))
    base += bezier((792, 372), (700, 340), (360, 340), (252, 374))
    c.poly(base, (BREAD_D[0], BREAD_D[1], BREAD_D[2], 120))
    c.paste_blur(lambda s: s.ell(470, 128, 790, 300, (255, 222, 150, 130)), 26)
    # re-ink the silhouette after soft shading
    c.d.line(pts(body, c.dy) + [pts(body, c.dy)[0]], fill=INK, width=sc(7),
             joint="curve")

    # the proud slash / ear along the dome
    slash = bezier((452, 252), (560, 176), (680, 168), (762, 226), 36)
    c.line(slash, (252, 226, 176), 22)
    c.line(slash, (255, 242, 214), 11)
    ear = bezier((470, 238), (580, 158), (692, 152), (770, 214), 36)
    c.line(ear, GOLD_D, 8)
    # two curved scores on the big dome so it reads as sourdough, not cake
    for (x0, y0, x1, y1) in [(596, 286, 700, 262), (622, 324, 728, 302)]:
        c.line(bezier((x0, y0), (x0 + 34, y0 - 16), (x1 - 34, y1 - 14),
                      (x1, y1), 20), (240, 202, 146), 8)
    # smaller scoring cuts on the squashed side
    for (x0, y0, x1, y1) in [(300, 318, 356, 296), (330, 344, 392, 322)]:
        c.line(bezier((x0, y0), (x0 + 20, y0 - 12), (x1 - 20, y1 - 10),
                      (x1, y1), 16), (248, 226, 184), 9)

    # flour dusting on top + speckles
    for cx, cy, r, sd in [(560, 182, 46, 21), (672, 206, 34, 22),
                          (376, 282, 26, 23)]:
        c.blob(cx, cy, r, (FLOUR[0], FLOUR[1], FLOUR[2], 105),
               wobble=0.16, seed=sd)
    for i in range(70):
        x, y = rng.uniform(280, 790), rng.uniform(150, 360)
        if (x - 540) ** 2 / 290 ** 2 + (y - 260) ** 2 / 130 ** 2 < 1:
            c.circ(x, y, rng.uniform(2, 5), (255, 244, 220, 170))
    # toasted spots
    for cx, cy, r in [(806, 322, 20), (292, 348, 16), (640, 330, 14)]:
        c.blob(cx, cy, r, (150, 82, 34, 130), seed=int(cx))

    # steam curls + one heart: fresh from the oven, loved already
    def steam(s):
        for x0, ybase in [(420, 190), (640, 146)]:
            curl = []
            for i in range(25):
                t = i / 24
                curl.append((x0 + 18 * math.sin(t * 5.2), ybase - t * 84))
            s.line(curl, (255, 255, 255, 115), 8)
    c.paste_blur(steam, 6)
    c.dy = 0
    heart(c, 522, 44, 26, CORAL)


def draw_robot(c):
    cx = 512
    # ground shadow on the counter
    c.paste_blur(lambda s: s.ell(330, 884, 700, 946, (40, 22, 12, 120)), 14)

    # arms raised high, holding the board (behind body, hands on board)
    for side in (-1, 1):
        sh = (cx + side * 118, 640)
        el = (cx + side * 208, 566)
        hand = (cx + side * 212, 380)
        c.line([sh, el, hand], INK, 46)
        c.line([sh, el, hand], MINT, 34)
        c.circ(el[0], el[1], 22, TEAL_L, INK, 5)          # elbow joint
        c.circ(el[0], el[1], 8, CORAL, INK, 3)
        # floury mitten hand gripping under the board, fingers curled up
        c.ell(hand[0] - 36, hand[1] - 20, hand[0] + 36, hand[1] + 36,
              CREAM, INK, 6)
        for dx in (-20, 0, 20):
            c.ell(hand[0] + dx - 11, hand[1] - 34, hand[0] + dx + 11,
                  hand[1] + 2, CREAM, INK, 4)
        c.blob(hand[0] + side * 8, hand[1] + 8, 18,
               (FLOUR[0], FLOUR[1], FLOUR[2], 220), seed=side + 40)

    # stubby legs + big boots (tiny robot, huge effort)
    for side in (-1, 1):
        c.rr(cx + side * 78 - 26, 812, cx + side * 78 + 26, 876, 14,
             TEAL, INK, 5)
        c.rr(cx + side * 84 - 52, 862, cx + side * 84 + 58, 912, 20,
             CORAL, INK, 6)
        c.rr(cx + side * 84 - 52, 892, cx + side * 84 + 58, 912, 10,
             CORAL_D)
        c.blob(cx + side * 84 + 18, 878, 16,
               (FLOUR[0], FLOUR[1], FLOUR[2], 230), seed=side + 50)

    # round little body in a baker's apron
    c.rr(cx - 138, 612, cx + 138, 842, 64, MINT, INK, 7)
    c.ell(cx - 138, 612, cx + 30, 760, (255, 255, 255, 70))   # sheen
    # apron
    apron = [(cx - 104, 652), (cx + 104, 652), (cx + 122, 830),
             (cx - 122, 830)]
    c.poly(apron, (255, 248, 232), INK, 6)
    c.line([(cx - 104, 652), (cx - 58, 612)], INK, 7)          # straps
    c.line([(cx + 104, 652), (cx + 58, 612)], INK, 7)
    c.rr(cx - 104, 640, cx + 104, 676, 10, CORAL, INK, 4)      # waistband
    heart(c, cx, 716, 34, CORAL)                               # apron heart
    # wooden spoon tucked in the apron pocket
    c.line([(cx + 36, 786), (cx + 54, 736)], WOOD_D, 10)
    c.ell(cx + 40, 706, cx + 68, 742, WOOD, INK, 4)
    c.ell(cx + 47, 714, cx + 61, 734, (176, 118, 72))
    c.rr(cx - 62, 762, cx + 62, 822, 14, (255, 240, 216), INK, 4)  # pocket
    c.line([(cx - 62, 786), (cx + 62, 786)], INK, 3)
    # flour handprint on the apron + dust
    c.blob(cx - 76, 724, 22, (FLOUR[0], FLOUR[1], FLOUR[2], 235), seed=61)
    for dx, dy in [(-16, -26), (0, -32), (16, -26)]:
        c.circ(cx - 76 + dx, 724 + dy, 8, (FLOUR[0], FLOUR[1], FLOUR[2], 235))
    c.blob(cx + 84, 806, 26, (FLOUR[0], FLOUR[1], FLOUR[2], 200), seed=62)
    # neckerchief
    c.poly([(cx - 62, 606), (cx + 62, 606), (cx, 668)], CORAL, INK, 5)
    c.circ(cx, 614, 15, CORAL_D, INK, 4)

    # head: big, earnest, looking up at his masterpiece
    c.rr(cx - 152, 414, cx + 152, 624, 72, CREAM, INK, 7)
    c.ell(cx - 152, 414, cx + 10, 540, (255, 255, 255, 90))
    # ear knobs
    for side in (-1, 1):
        c.rr(cx + side * 152 - (26 if side > 0 else 0) - (0 if side > 0 else 26),
             500, cx + side * 152 + (26 if side > 0 else 0) + (0 if side > 0 else 26),
             556, 12, TEAL_L, INK, 5)
        c.circ(cx + side * 166, 528, 10, CORAL, INK, 3)
    # face screen
    c.rr(cx - 122, 448, cx + 122, 592, 56, (38, 52, 62), INK, 5)
    c.ell(cx - 122, 448, cx - 10, 540, (255, 255, 255, 36))
    # huge shining eyes, pupils up toward the loaf, proud sparkle
    for side in (-1, 1):
        ex = cx + side * 58
        c.ell(ex - 36, 474, ex + 36, 550, (255, 255, 255))
        c.circ(ex, 492, 21, (38, 52, 62))                      # pupils up
        c.circ(ex - 7, 484, 8, (255, 255, 255))
        c.circ(ex + 8, 500, 4, (255, 255, 255))
        # raised happy brows on the screen, clear of the hat band
        c.arc(ex - 30, 464, ex + 30, 500, 205, 335, (255, 226, 170), 7)
    # open delighted smile
    c.pieslice(cx - 46, 524, cx + 46, 600, 12, 168, (122, 52, 44))
    c.arc(cx - 46, 524, cx + 46, 600, 12, 168, CREAM, 6)
    c.ell(cx - 22, 564, cx + 22, 592, (240, 130, 120))         # tongue
    # rosy cheeks
    for side in (-1, 1):
        c.ell(cx + side * 96 - 26, 540, cx + side * 96 + 26, 574,
              (248, 150, 130, 190))
    # flour dusted all over his face and head
    c.blob(cx - 118, 452, 30, (FLOUR[0], FLOUR[1], FLOUR[2], 235), seed=71)
    c.blob(cx + 124, 600, 24, (FLOUR[0], FLOUR[1], FLOUR[2], 220), seed=72)
    c.blob(cx - 40, 428, 20, (FLOUR[0], FLOUR[1], FLOUR[2], 200), seed=73)
    for i in range(30):
        c.circ(rng.uniform(cx - 140, cx + 140), rng.uniform(424, 616),
               rng.uniform(2, 5), (FLOUR[0], FLOUR[1], FLOUR[2], 180))

    # chef hat squashed flat under the board he is holding up: three soft
    # puffs squeezed into the gap, band across the forehead
    for dx in (-84, 0, 84):
        c.ell(cx + dx - 58, 380, cx + dx + 58, 446, (255, 252, 246), INK, 5)
    c.rr(cx - 128, 418, cx + 128, 464, 16, (255, 244, 224), INK, 5)
    c.line([(cx - 128, 441), (cx + 128, 441)], (226, 208, 168), 4)
    c.blob(cx - 70, 428, 16, (FLOUR[0], FLOUR[1], FLOUR[2], 170),
           wobble=0.16, seed=81)


def draw_air(c):
    # flour motes drifting in the warm light + a few sparkles of pride
    for i in range(90):
        x, y = rng.uniform(24, 1000), rng.uniform(30, 900)
        c.circ(x, y, rng.uniform(2, 5), (255, 252, 240, rng.randint(60, 170)))
    for cx, cy, s in [(176, 470, 20), (856, 452, 24), (250, 150, 16),
                      (792, 120, 15)]:
        seq = [(cx, cy - s), (cx + s * 0.28, cy - s * 0.28), (cx + s, cy),
               (cx + s * 0.28, cy + s * 0.28), (cx, cy + s),
               (cx - s * 0.28, cy + s * 0.28), (cx - s, cy),
               (cx - s * 0.28, cy - s * 0.28)]
        c.poly(seq, (255, 224, 140, 235))
    # flour footprints trailing to the hero
    for i, (x, y) in enumerate([(300, 958), (372, 934), (650, 940),
                                (724, 962)]):
        c.blob(x, y, 15, (FLOUR[0], FLOUR[1], FLOUR[2], 170), seed=90 + i)


def main():
    c = Canvas()
    draw_background(c)
    draw_props(c)
    draw_robot(c)      # arms/hands first so the board rests on them
    draw_loaf(c)
    draw_air(c)
    # gentle vignette to stage the hero
    vig = Image.new("RGBA", c.img.size, (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.ellipse(box(-260, -200, 1284, 1224), fill=(0, 0, 0, 0))
    # (invert: darken corners)
    dark = Image.new("RGBA", c.img.size, (24, 14, 8, 120))
    mask = Image.new("L", c.img.size, 0)
    md = ImageDraw.Draw(mask)
    md.ellipse(box(-240, -180, 1264, 1204), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(sc(90)))
    c.img = Image.composite(c.img, Image.alpha_composite(
        c.img.convert("RGBA"), dark).convert("RGB"), mask)
    img = c.img.resize((W, H), Image.LANCZOS)
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    try:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        img.save(out, optimize=True)
    except OSError:
        img.save("entry.png", optimize=True)


if __name__ == "__main__":
    main()
