"""Draws the Solaine Realm map and one postcard per place, in the site's palette.

run:  python _tools/draw_map.py
writes assets/img/realm-map.svg and assets/img/place-<id>.svg
(Jekyll skips folders that start with an underscore, so this file is not published.)
"""
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets", "img")

PAPER = "#fbf1dc"
PAPER_DEEP = "#f3e2bd"
SUN = "#f2b935"
SUN_DEEP = "#e0952b"
INK = "#2b2d5c"
INK_SOFT = "#4b4e85"
RED = "#d9483b"
GINGER = "#e8893a"
GINGER_DARK = "#b8621f"
BROWN = "#7a4a2a"
WOOD = "#c98d4e"
LEAF = "#5e7b5a"
LEAF_DARK = "#48624a"
LEAF_LIGHT = "#86a275"
GRASS = "#c9d29c"
GRASS_DARK = "#a9b885"
SAND = "#f3e2bd"
STONE = "#e2d5b6"
STONE_DARK = "#bba987"
WATER = "#8f98d0"
WATER_LIGHT = "#bcc2ea"
STEEL = "#b3b9e3"
SEA = INK
SHALLOW = "#3a3d7a"
PATH = "#ecd29c"

W, H = 1000, 700


# ------------------------------------------------------------------ helpers

def attrs(d):
    return " ".join('%s="%s"' % (k.rstrip("_").replace("_", "-"), v) for k, v in d.items() if v is not None)


def el(tag, **a):
    return "<%s %s/>" % (tag, attrs(a))


def rect(x, y, w, h, fill, stroke=INK, sw=2.5, rx=None, **a):
    return el("rect", x=r(x), y=r(y), width=r(w), height=r(h), rx=rx, fill=fill,
              stroke=stroke if sw else None, stroke_width=sw or None, **a)


def circle(cx, cy, rad, fill, stroke=INK, sw=2.5, **a):
    return el("circle", cx=r(cx), cy=r(cy), r=r(rad), fill=fill, stroke=stroke if sw else None,
              stroke_width=sw or None, **a)


def ellipse(cx, cy, rx, ry, fill, stroke=INK, sw=2.5, **a):
    return el("ellipse", cx=r(cx), cy=r(cy), rx=r(rx), ry=r(ry), fill=fill,
              stroke=stroke if sw else None, stroke_width=sw or None, **a)


def poly(pts, fill, stroke=INK, sw=2.5, **a):
    return el("polygon", points=" ".join("%s,%s" % (r(x), r(y)) for x, y in pts), fill=fill,
              stroke=stroke if sw else None, stroke_width=sw or None, stroke_linejoin="round", **a)


def path(d, fill="none", stroke=INK, sw=2.5, **a):
    return el("path", d=d, fill=fill, stroke=stroke if sw else None, stroke_width=sw or None,
              stroke_linecap="round", stroke_linejoin="round", **a)


def line(x1, y1, x2, y2, stroke=INK, sw=2.5, **a):
    return el("line", x1=r(x1), y1=r(y1), x2=r(x2), y2=r(y2), stroke=stroke, stroke_width=sw,
              stroke_linecap="round", **a)


def g(content, x=0, y=0, **a):
    t = 'transform="translate(%s %s)" ' % (r(x), r(y)) if (x or y) else ""
    return "<g %s%s>%s</g>" % (t, attrs(a), content)


def r(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


def shadow(x, y, rx, ry):
    return ellipse(x, y, rx, ry, INK, sw=0, opacity=".16")


def smooth(pts, closed=False):
    """Catmull-Rom spline through pts, as an SVG path."""
    n = len(pts)

    def get(i):
        return pts[i % n] if closed else pts[min(max(i, 0), n - 1)]

    d = ["M%s %s" % (r(pts[0][0]), r(pts[0][1]))]
    for i in range(n if closed else n - 1):
        p0, p1, p2, p3 = get(i - 1), get(i), get(i + 1), get(i + 2)
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d.append("C%s %s %s %s %s %s" % tuple(r(v) for v in c1 + c2 + p2))
    return " ".join(d) + (" Z" if closed else "")


def densify(pts, step=12):
    out = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / step))
        out += [(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n) for i in range(n)]
    return out + [pts[-1]]


def inside(pt, poly_pts):
    x, y = pt
    hit = False
    for (x1, y1), (x2, y2) in zip(poly_pts, poly_pts[1:] + poly_pts[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def edge_dist(pt, poly_pts):
    best = 1e9
    for (x1, y1), (x2, y2) in zip(poly_pts, poly_pts[1:] + poly_pts[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((pt[0] - x1) * dx + (pt[1] - y1) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(pt[0] - x1 - t * dx, pt[1] - y1 - t * dy))
    return best


def sprite(rows, x, y, s, pal):
    out = []
    for ry, row in enumerate(rows):
        rx = 0
        while rx < len(row):
            ch = row[rx]
            if ch not in pal:
                rx += 1
                continue
            end = rx
            while end < len(row) and row[end] == ch:
                end += 1
            out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>'
                       % (r(x + rx * s), r(y + ry * s), r((end - rx) * s), r(s), pal[ch]))
            rx = end
    return "".join(out)


CAT = [
    "..........o..o.",
    "..........oooo.",
    "o.........oeoeo",
    "o.........ooooo",
    ".oooosoosooonp.",
    "..ooosoosoooo..",
    "..oooooooooo...",
    "..o.o....o.o...",
    "..d.d....d.d...",
]
CAT_PAL = {"o": GINGER, "s": GINGER_DARK, "e": INK, "n": INK, "p": "#f4a7a0", "d": GINGER_DARK}
BOX = [
    "bbbbbbbbbbbb",
    "BbbbbbbbbbbB",
    "BBBBBBBBBBBB",
    "BkkkkkkkkkkB",
    "BkkkkttkkkkB",
    "BkkkkkkkkkkB",
    "BBBBBBBBBBBB",
]
BOX_PAL = {"b": "#d9a466", "B": BROWN, "k": WOOD, "t": "#e9c9a0"}


# ------------------------------------------------------------------ scenery

def tree(x, y, s=1.0, kind="green"):
    if kind == "pine":
        return (shadow(x, y, 11 * s, 4 * s)
                + rect(x - 2 * s, y - 8 * s, 4 * s, 8 * s, BROWN, sw=1.5)
                + poly([(x, y - 40 * s), (x - 12 * s, y - 18 * s), (x + 12 * s, y - 18 * s)], LEAF_DARK, sw=2)
                + poly([(x, y - 30 * s), (x - 14 * s, y - 6 * s), (x + 14 * s, y - 6 * s)], LEAF, sw=2))
    canopy, light = (SUN_DEEP, SUN) if kind == "autumn" else (LEAF, LEAF_LIGHT)
    out = (shadow(x, y, 14 * s, 5 * s)
           + rect(x - 2.5 * s, y - 11 * s, 5 * s, 11 * s, BROWN, sw=1.5)
           + circle(x, y - 21 * s, 13 * s, canopy, sw=2)
           + circle(x - 4.5 * s, y - 25 * s, 4.5 * s, light, sw=0))
    if kind == "autumn":
        out += circle(x + 5 * s, y - 17 * s, 2 * s, RED, sw=0) + circle(x - 3 * s, y - 14 * s, 2 * s, RED, sw=0)
    return out


def mountain(x, y, w, h):
    top = (x, y - h)
    out = poly([(x - w / 2, y), top, (x + w / 2, y)], "#e8d1a0")
    out += poly([top, (x + w / 2, y), (x + w * 0.08, y)], "#d4b57d", sw=0)
    out += path("M%s %s L%s %s L%s %s" % (r(x - w / 2), r(y), r(top[0]), r(top[1]), r(x + w / 2), r(y)), sw=2.5)
    cap = h * 0.3
    out += poly([top, (x - w * cap / h / 2, y - h + cap), (x - w * 0.05, y - h + cap * 0.7),
                 (x + w * 0.04, y - h + cap * 1.05), (x + w * cap / h / 2, y - h + cap)], PAPER, sw=2)
    return out


def house(x, y, roof=RED, s=1.0):
    return (rect(x - 6 * s, y - 7 * s, 12 * s, 9 * s, PAPER, sw=1.3)
            + poly([(x - 8 * s, y - 6 * s), (x, y - 13 * s), (x + 8 * s, y - 6 * s)], roof, sw=1.3)
            + rect(x - 1.5 * s, y - 3 * s, 3 * s, 5 * s, INK, sw=0))


def banner(x, y, s=1.0):
    return (rect(x, y, 9 * s, 16 * s, LEAF, sw=1.5)
            + poly([(x, y + 16 * s), (x + 4.5 * s, y + 12 * s), (x + 9 * s, y + 16 * s)], PAPER_DEEP, sw=0)
            + ellipse(x + 4.5 * s, y + 7 * s, 2 * s, 3.4 * s, SUN, sw=0))


# ------------------------------------------------------------------ places

def guild():
    rays = "".join(line(8 + 50 * math.cos(a), -52 + 50 * math.sin(a), 8 + 62 * math.cos(a),
                        -52 + 62 * math.sin(a), SUN_DEEP, 4)
                   for a in [i * math.pi / 6 for i in range(12)])
    return (ellipse(0, 30, 104, 34, GRASS)
            + rays + circle(8, -52, 44, SUN, SUN_DEEP, 3)
            + tree(-74, 34, 1.15, "pine") + tree(-54, 40, 0.85, "pine")
            + rect(18, -50, 10, 22, BROWN)
            + rect(-36, -14, 72, 44, PAPER, sw=3)
            + poly([(-46, -12), (0, -54), (46, -12)], RED, sw=3)
            + circle(0, -28, 6, SUN, sw=2)
            + rect(-8, 8, 16, 22, BROWN, sw=2) + circle(4, 20, 1.4, SUN, sw=0)
            + rect(-28, 0, 14, 12, SUN, sw=2) + rect(14, 0, 14, 12, SUN, sw=2)
            + g(circle(23, -60, 5, PAPER, sw=1.5) + circle(28, -72, 7, PAPER, sw=1.5)
                + circle(22, -87, 9, PAPER, sw=1.5), class_="smoke")
            + tree(74, 36, 1.0, "green") + tree(60, 46, 0.7, "autumn"))


CALICO = [
    "..........k..o.",
    "..........kkoo.",
    "k.........kekeo",
    "k.........ooooo",
    ".kssoookkorrnp.",
    "..ssookkooooo..",
    "..oooooooooo...",
    "..o.o....o.o...",
    "..g.g....g.g...",
]
CALICO_PAL = {"o": "#fffaf0", "s": GINGER, "k": "#4a3426", "e": INK, "n": INK, "p": "#f4a7a0", "r": RED, "g": "#d9cdb8"}
TEAL = "#3f8f86"
TEAL_DARK = "#2f6f68"
BOX_GREEN = "#3f7a52"
SKIN = "#e8b98f"


def heart(x, y, s, fill=RED):
    return path("M%s %s C%s %s %s %s %s %s C%s %s %s %s %s %s Z" % tuple(r(v) for v in (
        x, y + s * .9, x - s * 1.6, y - s * .2, x - s * .6, y - s * 1.3, x, y - s * .4,
        x + s * .6, y - s * 1.3, x + s * 1.6, y - s * .2, x, y + s * .9)), fill, sw=1.5)


def palm_tree(x, y):
    fronds = "".join(path("M%s %s q%s %s %s %s" % (r(x + 6), r(y - 58), r(dx * .5), r(dy - 14), r(dx), r(dy)), "none", LEAF, 5)
                     for dx, dy in [(-26, 6), (-18, 16), (24, 4), (20, 16), (-4, -16), (10, -14)])
    return (shadow(x, y, 14, 4) + path("M%s %s q-6 -30 %s %s" % (r(x), r(y), r(6), r(-58)), "none", BROWN, 5)
            + fronds + circle(x + 4, y - 54, 3, BROWN, sw=1) + circle(x + 9, y - 53, 3, BROWN, sw=1))


def pawstep():
    planks = "".join(line(-86, -46 + 12 * i, 86, -46 + 12 * i, "#b9834a", 1.5) for i in range(1, 8))
    rail = "".join(path("M%s -62 q-4 6 0 12 q4 6 0 12" % r(-80 + 13 * i), "none", BROWN, 3) for i in range(13))
    mat = rect(-80, 10, 58, 34, "#e9c98a", INK, 1.8, rx=3)
    mat += "".join(rect(-76 + 10 * i, 14 + 8 * (j % 2) + 8 * (j // 2) * 2, 5, 5, RED, sw=0, opacity=".75")
                   for i in range(5) for j in range(3))
    basket = (rect(-78, -40, 26, 20, SUN_DEEP, rx=7, sw=2)
              + path("M-76 -30 l4 -4 l4 4 l4 -4 l4 4 l4 -4 l4 4", "none", RED, 2)
              + ellipse(-65, -41, 14, 4, SUN, sw=2))
    stool = (rect(-30, -14, 6, 26, TEAL_DARK, sw=2) + rect(0, -14, 6, 26, TEAL_DARK, sw=2)
             + rect(-26, 0, 28, 4, TEAL_DARK, sw=1.5) + rect(-36, -24, 48, 10, TEAL, rx=2, sw=2.5))
    box = (poly([(20, -8), (27, -24), (67, -24), (64, -8)], "#e9c9a0", sw=2)
           + rect(16, -8, 52, 38, "#d9a466", sw=2.5)
           + rect(16, 7, 52, 12, BOX_GREEN, sw=1.5)
           + circle(29, 13, 3.6, PAPER_DEEP, sw=0) + circle(53, 13, 3.6, PAPER_DEEP, sw=0)
           + circle(29, 13, 1.4, SUN_DEEP, sw=0) + circle(53, 13, 1.4, SUN_DEEP, sw=0)
           + poly([(68, -8), (84, -18), (82, 4), (68, 10)], "#e9c9a0", sw=2)
           + poly([(16, -8), (4, -16), (8, 4), (16, 8)], "#e9c9a0", sw=2))
    return (rect(-90, -50, 180, 104, "#d9a466", rx=6, sw=3) + planks
            + rect(-92, -66, 184, 6, WOOD, sw=2) + rail + rect(-92, -42, 184, 5, WOOD, sw=2)
            + rect(-96, -74, 9, 32, BROWN, sw=2) + rect(87, -74, 9, 32, BROWN, sw=2)
            + mat + basket + shadow(-12, 14, 30, 4) + stool
            + sprite(CALICO, -54, -57, 3.6, CALICO_PAL)
            + shadow(44, 32, 30, 4) + box
            + palm_tree(104, 46))


def couple():
    groom = (rect(10, -16, 14, 14, INK_SOFT, rx=4, sw=1.6) + rect(10, -8, 14, 4, SUN, sw=0)
             + circle(17, -21, 5, SKIN, sw=1.4) + rect(12.5, -28, 9, 4.5, INK, sw=0))
    bride = (path("M-25 -2 L-23 -16 Q-17 -20 -11 -16 L-9 -2 Z", PAPER, sw=1.6)
             + circle(-17, -21, 6, PAPER, sw=1.4) + circle(-17, -20.5, 3.4, SKIN, sw=0)
             + circle(-17, -28, 2, SUN, sw=0))
    return bride + groom


def pelita():
    lamps = ""
    for lx, ly in [(-86, 34), (-54, 56), (54, 56), (86, 34)]:
        lamps += (circle(lx, ly - 12, 10, SUN, sw=0, opacity=".38", class_="glow")
                  + path("M%s %s q7 9 14 0 z" % (r(lx - 7), r(ly - 4)), SUN_DEEP, sw=1.6)
                  + path("M%s %s q-5 -5 0 -12 q5 7 0 12 z" % (r(lx), r(ly - 4)), GINGER, sw=1.2))
    manggar = ""
    for mx in (-20, 20):
        manggar += line(mx, 66, mx, 24, BROWN, 2.5)
        manggar += "".join(circle(mx + 9 * math.cos(a), 22 + 9 * math.sin(a), 2.6, c, sw=0.8)
                           for a, c in zip([i * 0.78 - 3.9 for i in range(6)], [RED, SUN, GINGER, PAPER, RED, SUN]))
    cake = (rect(-98, -2, 34, 5, BROWN, sw=1.5)
            + rect(-94, -14, 26, 12, PAPER, sw=2) + rect(-90, -24, 18, 10, PAPER, sw=2) + rect(-86, -32, 10, 8, PAPER, sw=2)
            + "".join(circle(cx, cy, 1.6, RED, sw=0) for cx, cy in [(-89, -8), (-81, -8), (-73, -8), (-85, -19), (-77, -19)])
            + heart(-81, -37, 3.2))
    board = (line(78, -26, 70, 4, BROWN, 2.5) + line(78, -26, 88, 4, BROWN, 2.5)
             + rect(62, -50, 32, 38, PAPER, sw=2, rx=2) + rect(72, -53, 12, 5, SUN_DEEP, sw=1.5, rx=1.5)
             + "".join(path("M%s %s l2.5 2.5 l4 -5" % (66, -40 + 9 * i), "none", LEAF, 2) + line(75, -39 + 9 * i, 89, -39 + 9 * i, INK_SOFT, 1.8)
                       for i in range(3))
             + heart(78, -14, 2.4))
    rings = circle(-5, -90, 7, "none", SUN, 3) + circle(5, -90, 7, "none", SUN_DEEP, 3)
    flowers = "".join(circle(fx, fy, 3, c, sw=1)
                      for fx, fy, c in [(-26, -44, RED), (-14, -48, GINGER), (0, -46, RED), (14, -48, GINGER),
                                        (26, -44, RED), (-30, -32, GINGER), (30, -32, GINGER)])
    return (ellipse(0, 22, 102, 48, PAPER)
            + path("M-12 70 L-8 12 L8 12 L12 70 Z", "#f6d0c8", sw=0, opacity=".9")
            + rect(-46, -60, 7, 60, PAPER, sw=2) + rect(39, -60, 7, 60, PAPER, sw=2)
            + rect(-36, -54, 72, 50, PAPER, sw=2) + flowers
            + rect(-28, -20, 20, 18, SUN, rx=3, sw=1.8) + rect(8, -20, 20, 18, SUN, rx=3, sw=1.8)
            + couple()
            + rect(-52, -4, 104, 16, SUN_DEEP, rx=3) + rect(-40, 12, 80, 8, PAPER_DEEP, rx=2, sw=2)
            + path("M-60 -58 Q0 -104 60 -58 Z", SUN, sw=3)
            + "".join(circle(-50 + 12.5 * i, -58, 3.4, RED, sw=1.2) for i in range(9))
            + rings + heart(-64, -66, 4) + line(-64, -62, -58, -40, INK_SOFT, 1) + heart(-52, -76, 3.4, GINGER)
            + line(-52, -72, -50, -46, INK_SOFT, 1)
            + cake + board + lamps + manggar)


def ring(x, y, rx, ry, roofs, seed, rot=0):
    rnd = random.Random(seed)
    tr = "rotate(%s %s %s)" % (r(rot), r(x), r(y)) if rot else None
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    out = ellipse(x, y, rx, ry, PAPER_DEEP, sw=0, transform=tr)
    hs = []
    for _ in range(int(rx * ry / 120)):
        a, d = rnd.random() * 2 * math.pi, math.sqrt(rnd.random()) * 0.7
        lx, ly = math.cos(a) * rx * d, math.sin(a) * ry * d
        hs.append((x + lx * ca - ly * sa, y + lx * sa + ly * ca + 4))
    for hx, hy in sorted(hs, key=lambda p: p[1]):
        out += house(hx, hy, rnd.choice(roofs), 0.85)
    out += ellipse(x, y, rx, ry, "none", INK, 9, transform=tr) + ellipse(x, y, rx, ry, "none", STONE, 5, transform=tr)
    out += ellipse(x, y, rx, ry, "none", STONE_DARK, 2, stroke_dasharray="2 5", transform=tr)
    return out


def celestial():
    """Guild City, laid out like a paw print: four toe districts above one palm district."""
    toes = [(-94, -6, 31, 26, -30), (-37, -50, 32, 27, -10), (37, -50, 32, 27, 10), (94, -6, 31, 26, 30)]
    out = ellipse(0, 24, 152, 102, STONE_DARK) + ellipse(0, 12, 152, 100, GRASS)
    for i, (tx, ty, rx, ry, rot) in enumerate(toes):
        out += ring(tx, ty, rx, ry, [RED, INK_SOFT, SUN_DEEP], 10 + i, rot)
    out += ring(0, 50, 80, 46, [RED, INK_SOFT, SUN_DEEP], 3)
    out += (shadow(0, 56, 16, 4) + rect(-9, 8, 18, 48, STONE, sw=2.5)
            + poly([(-13, 8), (0, -18), (13, 8)], INK_SOFT, sw=2.5)
            + rect(-5, 14, 10, 10, INK, sw=0) + circle(0, 20, 3, SUN, sw=0)
            + banner(-27, 22, 1) + banner(18, 22, 1))
    out += path("M-14 98 v-8 a14 14 0 0 1 28 0 v8 z", INK, sw=0)  # main gate
    out += g(shadow(0, 2, 16, 4) + line(-10, 0, -6, -50, BROWN, 3) + line(10, 0, 6, -50, BROWN, 3)
             + line(-9, -12, 8, -30, BROWN, 2) + line(9, -12, -8, -30, BROWN, 2)
             + rect(-13, -56, 26, 8, WOOD, sw=2) + poly([(-15, -56), (0, -72), (15, -56)], RED, sw=2)
             + line(0, -72, 0, -84, INK, 1.5) + poly([(0, -84), (11, -80), (0, -76)], LEAF, sw=1), -158, 40)
    return out


def ruins():
    return (shadow(0, 4, 34, 6)
            + rect(-26, -44, 12, 48, STONE, sw=2.5) + rect(14, -30, 12, 34, STONE, sw=2.5)
            + path("M-26 -44 A26 26 0 0 1 14 -58", "none", INK, 12) + path("M-26 -44 A26 26 0 0 1 14 -58", "none", STONE, 7)
            + poly([(18, 6), (32, 0), (38, 8), (24, 12)], STONE, sw=2)
            + "".join(circle(cx, cy, 2.6, LEAF, sw=0) for cx, cy in [(-24, -30), (-18, -20), (-25, -12), (20, -20)]))


def watermill():
    spokes = "".join(line(-22, -14, -22 + 13 * math.cos(a), -14 + 13 * math.sin(a), BROWN, 2)
                     for a in [i * math.pi / 4 for i in range(8)])
    return (shadow(4, 2, 26, 5)
            + circle(-22, -14, 15, WOOD, sw=2.5) + spokes + circle(-22, -14, 4, BROWN, sw=1.5)
            + rect(-10, -26, 32, 28, PAPER, sw=2.5) + poly([(-15, -24), (6, -42), (27, -24)], RED, sw=2.5)
            + rect(1, -14, 9, 16, BROWN, sw=2) + rect(-6, -20, 7, 7, SUN, sw=1.8))


def docking():
    grid = "".join(line(-60 + 15 * i, -34, -60 + 15 * i, 44, PAPER_DEEP, 1.5) for i in range(1, 8))
    grid += "".join(line(-60, -34 + 15 * i, 60, -34 + 15 * i, PAPER_DEEP, 1.5) for i in range(1, 6))
    joints = [(-33, 22), (-30, -20), (10, -40), (30, -12)]
    arm = "".join(line(a[0], a[1], b[0], b[1], INK, 14) for a, b in zip(joints, joints[1:]))
    arm += "".join(line(a[0], a[1], b[0], b[1], STEEL, 8) for a, b in zip(joints, joints[1:]))
    arm += "".join(circle(x, y, 6, PAPER, sw=2.5) for x, y in joints[:3])
    return (rect(-62, -36, 124, 82, PAPER, rx=10) + grid
            + rect(12, -12, 40, 34, "none", LEAF, 2.5, stroke_dasharray="5 4")
            + rect(21, 0, 22, 15, RED, sw=2)
            + rect(-50, 20, 34, 14, INK, rx=3, sw=0) + arm
            + rect(26, -14, 9, 7, SUN, sw=1.8)
            + line(26, -5, 24, 4, INK, 3) + line(35, -5, 37, 4, INK, 3))


def maze():
    def gx(v):
        return -50 + 20 * v
    walls = [((0, 0), (4, 0)), ((5, 0), (5, 5)), ((1, 5), (5, 5)), ((0, 0), (0, 5)),
             ((1, 0), (1, 2)), ((1, 4), (3, 4)), ((3, 2), (3, 4)), ((3, 2), (5, 2)), ((2, 3), (2, 4)), ((4, 3), (4, 5))]
    hedge = "".join(line(gx(a[0]), gx(a[1]), gx(b[0]), gx(b[1]), INK, 11) for a, b in walls)
    hedge += "".join(line(gx(a[0]), gx(a[1]), gx(b[0]), gx(b[1]), LEAF, 7) for a, b in walls)
    cells = [(0, 4), (0, 3), (1, 3), (1, 2), (2, 2), (2, 1), (3, 1), (4, 1), (4, 0)]
    pts = [(-40, 62)] + [(gx(c) + 10, gx(rw) + 10) for c, rw in cells] + [(40, -62)]
    route = path("M" + " L".join("%s %s" % (r(x), r(y)) for x, y in pts), "none", SUN_DEEP, 4, stroke_dasharray="0.1 8")
    star = poly([(40 + 8 * math.cos(-math.pi / 2 + i * math.pi / 5) * (1 if i % 2 == 0 else 0.45),
                  -62 + 8 * math.sin(-math.pi / 2 + i * math.pi / 5) * (1 if i % 2 == 0 else 0.45)) for i in range(10)], RED, sw=1.5)
    return (rect(-60, -60, 120, 120, GRASS, rx=8) + hedge + route
            + circle(-40, 62, 6, LEAF_LIGHT, sw=2) + star)


def pingpong():
    return (shadow(4, 30, 74, 10)
            + rect(-50, 18, 5, 16, INK, sw=0) + rect(45, 18, 5, 16, INK, sw=0)
            + poly([(-52, -10), (52, -10), (60, 22), (-60, 22)], INK_SOFT)
            + line(-56, 6, 56, 6, PAPER, 1.5)
            + rect(-2.5, -18, 5, 42, PAPER, sw=1.5)
            + path("M-40 -14 Q8 -74 54 -8", "none", SUN_DEEP, 2.5, stroke_dasharray="0.1 7")
            + circle(4, -43, 5, GINGER, sw=1.8)
            + rect(62, -16, 26, 36, STEEL, rx=5) + circle(75, -4, 5.5, SUN, sw=2)
            + line(75, -16, 75, -24, INK, 2) + circle(75, -26, 2.5, RED, sw=0)
            + line(62, 8, 54, 12, INK, 3) + circle(52, 6, 7, RED, sw=2)
            + rect(64, 20, 5, 12, INK, sw=0) + rect(81, 20, 5, 12, INK, sw=0))


def milling():
    chips = "".join(poly([(x, y), (x + 4, y - 2), (x + 3, y + 3)], GINGER, sw=0) for x, y in [(22, -4), (27, 8), (21, 16), (30, 0)])
    return (shadow(0, 34, 70, 8)
            + rect(-56, -30, 112, 64, PAPER, sw=2.5)
            + poly([(-64, -28), (0, -60), (64, -28)], INK_SOFT, sw=2.5)
            + circle(0, -40, 7, SUN, sw=2) + circle(0, -40, 2.5, INK, sw=0)
            + rect(-42, -16, 84, 50, INK, sw=0, opacity=".88")
            + rect(-28, -2, 40, 30, STEEL, sw=2) + rect(-14, -14, 12, 14, STEEL, sw=2)
            + rect(-34, 22, 52, 7, PAPER_DEEP, sw=1.8)
            + rect(-36, -10, 54, 32, PAPER, SUN, 2.5, rx=3, fill_opacity=".28")
            + chips)


# id: (draw, x, y, bbox for the postcard: x0, y0, w, h)
PLACES = {
    "guild": (guild, 440, 322, (-120, -125, 240, 190)),
    "pawstep": (pawstep, 215, 322, (-112, -92, 240, 160)),
    "celestial": (celestial, 790, 232, (-185, -112, 345, 250)),
    "pelita": (pelita, 820, 515, (-115, -115, 230, 195)),
    "docking": (docking, 165, 515, (-75, -60, 150, 125)),
    "astar": (maze, 315, 578, (-75, -80, 150, 160)),
    "pingpong": (pingpong, 440, 525, (-75, -70, 175, 120)),
    "milling": (milling, 580, 608, (-80, -75, 160, 125)),
}

ISLAND = [(120, 92), (300, 58), (520, 72), (700, 50), (880, 82), (955, 180), (940, 320), (962, 450),
          (905, 598), (760, 655), (560, 648), (400, 668), (230, 645), (92, 585), (58, 440), (80, 300), (52, 190)]
RIVER = [(585, 96), (605, 230), (588, 350), (652, 450), (694, 560), (684, 690)]
ROADS = [
    [(440, 352), (380, 346), (330, 336), (300, 330)],
    [(486, 330), (545, 298), (600, 284), (660, 292), (706, 300)],
    [(476, 352), (560, 414), (660, 466), (738, 496)],
    [(430, 360), (392, 400), (362, 440)],
    [(362, 440), (300, 466), (236, 486)],
    [(362, 440), (340, 480), (322, 508)],
    [(362, 440), (410, 466), (442, 488)],
    [(442, 488), (500, 520), (540, 560)],
]
MOUNTAINS = [(185, 168, 118, 72), (268, 158, 140, 86), (352, 166, 118, 62), (432, 150, 150, 82), (520, 166, 112, 58)]


def scenery_items():
    """Trees, as (base y, svg), kept off roads, rivers, places and the coast."""
    rnd = random.Random(7)
    keep_out = [(x, y, 92) for x, y in [(PLACES[k][1], PLACES[k][2]) for k in PLACES]]
    keep_out[PLACES_ORDER.index("celestial")] = (790, 240, 165)
    keep_out[PLACES_ORDER.index("guild")] = (440, 300, 118)
    keep_out += [(x, y, 22) for road in ROADS for x, y in densify(road)]
    keep_out += [(x, y, 26) for x, y in densify(RIVER)]
    keep_out += [(x, y - 40, 60) for x, y, w, h in MOUNTAINS]
    keep_out += [(672, 380, 46), (636, 180, 34), (362, 440, 24)]
    items, placed = [], []
    tries = 0
    while len(placed) < 80 and tries < 6000:
        tries += 1
        p = (rnd.uniform(60, 960), rnd.uniform(110, 670))
        if not inside(p, ISLAND) or edge_dist(p, ISLAND) < 34:
            continue
        if any(math.hypot(p[0] - x, p[1] - y) < rad for x, y, rad in keep_out):
            continue
        if any(math.hypot(p[0] - x, p[1] - y) < 26 for x, y in placed):
            continue
        placed.append(p)
        kind = "pine" if p[1] < 230 and rnd.random() < 0.7 else rnd.choice(["green", "green", "green", "autumn", "pine"])
        items.append((p[1], tree(p[0], p[1], rnd.uniform(0.75, 1.05), kind)))
    return items


PLACES_ORDER = list(PLACES)
POSTCARDS = ["pelita", "docking", "astar", "pingpong", "milling"]  # the others use real art


def realm_map():
    rnd = random.Random(3)
    out = [rect(0, 0, W, H, SEA, sw=0)]
    for _ in range(40):  # waves
        p = (rnd.uniform(10, 990), rnd.uniform(10, 690))
        if inside(p, ISLAND) or edge_dist(p, ISLAND) < 26:
            continue
        out.append(path("M%s %s q6 -6 12 0 q6 -6 12 0" % (r(p[0]), r(p[1])), "none", INK_SOFT, 2))
    island = smooth(ISLAND, closed=True)
    out.append(path(island, SHALLOW, SHALLOW, 34))
    out.append(path(island, "none", INK_SOFT, 2, stroke_dasharray="2 9", transform="translate(0 0)"))
    out.append(path(island, SAND, INK, 3.5))
    for cx, cy, rx, ry in [(150, 250, 90, 60), (110, 420, 70, 90), (300, 430, 110, 50), (520, 420, 80, 60),
                           (870, 410, 70, 50), (880, 620, 70, 34), (230, 600, 90, 40), (650, 120, 60, 40),
                           (560, 520, 60, 50), (760, 610, 80, 30)]:
        out.append(ellipse(cx, cy, rx, ry, GRASS, sw=0))
    river = smooth(RIVER)
    out.append(path(river, "none", INK, 24) + path(river, "none", WATER, 18)
               + path(river, "none", WATER_LIGHT, 3, stroke_dasharray="10 16"))
    for road in ROADS:
        d = smooth(road)
        out.append(path(d, "none", PATH, 13) + path(d, "none", SUN_DEEP, 3, stroke_dasharray="0.1 9"))
    for bx, by in [(600, 285), (660, 465)]:  # bridges
        out.append(rect(bx - 22, by - 9, 44, 18, WOOD, rx=2, sw=2.5)
                   + "".join(line(bx - 14 + 9 * i, by - 9, bx - 14 + 9 * i, by + 9, BROWN, 1.5) for i in range(4)))
    for x, y, w, h in MOUNTAINS:
        out.append(mountain(x, y, w, h))
    # signpost at the crossroads
    out.append(g(shadow(0, 2, 10, 3) + rect(-2, -30, 4, 32, BROWN, sw=1.5)
                 + poly([(-20, -28), (12, -28), (18, -23), (12, -18), (-20, -18)], PAPER, sw=1.8)
                 + poly([(20, -14), (-12, -14), (-18, -9), (-12, -4), (20, -4)], PAPER, sw=1.8), 362, 440))
    # compass and a little boat
    star = poly([(60 + 24 * math.cos(-math.pi / 2 + i * math.pi / 4) * (1 if i % 2 == 0 else 0.32),
                  640 + 24 * math.sin(-math.pi / 2 + i * math.pi / 4) * (1 if i % 2 == 0 else 0.32)) for i in range(8)], SUN, sw=2)
    out.append(circle(60, 640, 30, "none", PAPER, 2, opacity=".7") + star + circle(60, 640, 3, INK, sw=0)
               + '<text x="60" y="603" text-anchor="middle" font-family="Georgia, serif" font-weight="700" font-size="14" fill="%s">N</text>' % PAPER)
    out.append(g(path("M-22 0 h44 l-8 12 h-28 z", WOOD, sw=2) + line(0, 0, 0, -34, INK, 2)
                 + poly([(2, -32), (20, -6), (2, -6)], PAPER, sw=2), 958, 636))
    # everything that stands up, drawn back to front
    things = scenery_items()
    for key, (fn, x, y, box) in PLACES.items():
        things.append((y + 30, g(fn(), x, y, class_="place place-" + key)))
    things.append((392, g(ruins(), 672, 392)))
    things.append((196, g(watermill(), 636, 196)))
    for _, svg in sorted(things, key=lambda t: t[0]):
        out.append(svg)
    css = ("<style>.smoke circle{animation:puff 6s ease-in-out infinite}"
           ".smoke circle:nth-child(2){animation-delay:-2s}.smoke circle:nth-child(3){animation-delay:-4s}"
           "@keyframes puff{50%{transform:translateY(-3px)}}"
           ".glow{animation:flicker 2.4s ease-in-out infinite}"
           "@keyframes flicker{50%{opacity:.18}}"
           "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>")
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" role="img" '
            'aria-label="Hand-drawn map of the Solaine Realm">%s%s</svg>' % (W, H, css, "".join(out)))


def postcard(key):
    fn, x, y, (bx, by, bw, bh) = PLACES[key]
    body = rect(bx, by, bw, bh, SAND, sw=0) + ellipse(bx + bw / 2, by + bh * 0.62, bw * 0.48, bh * 0.36, GRASS, sw=0)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s %s %s %s">%s%s</svg>'
            % (r(bx), r(by), r(bw), r(bh), body, fn()))


if __name__ == "__main__":
    with open(os.path.join(OUT, "realm-map.svg"), "w", encoding="utf-8") as f:
        f.write(realm_map())
    for key in POSTCARDS:
        with open(os.path.join(OUT, "place-%s.svg" % key), "w", encoding="utf-8") as f:
            f.write(postcard(key))
    print("wrote realm-map.svg and", len(POSTCARDS), "postcards")
