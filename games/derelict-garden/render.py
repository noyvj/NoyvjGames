"""Derelict Garden -- the pictures, as SVG strings made here (never from typed text). Plants are flat low-poly facets in a 40x40 box that grow in
three steps; fixtures and ornaments are small icons. Each need and fixture is also named in words on the page, so no picture carries meaning alone."""

import math

OPEN = '<svg viewBox="0 0 40 40" aria-hidden="true" focusable="false">'
CLOSE = "</svg>"
LEAF = "#5fae62"
LEAF_DARK = "#3f8450"
STEM = "#4e8a4a"
SOIL = "#7a5438"
SOIL_DARK = "#553a28"


def poly(points, fill, extra=""):
    return '<polygon points="%s" fill="%s"%s/>' % (" ".join("%.1f,%.1f" % p for p in points), fill, extra)


def line(x1, y1, x2, y2, colour, width=2.2):
    return '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (x1, y1, x2, y2, colour, width)


def circle(x, y, r, fill):
    return '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (x, y, r, fill)


def shade_of(colour, factor):
    """A darker or lighter facet of a #rrggbb colour."""
    parts = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(p * factor))) for p in parts)


def leaf(x, y, angle, length, fill):
    """A two-facet leaf from (x, y) pointing at `angle` degrees (0 is right, -90 is up)."""
    a = math.radians(angle)
    tip = (x + math.cos(a) * length, y + math.sin(a) * length)
    mid = (x + math.cos(a) * length * 0.5, y + math.sin(a) * length * 0.5)
    w = length * 0.28
    left = (mid[0] - math.sin(a) * w, mid[1] + math.cos(a) * w)
    right = (mid[0] + math.sin(a) * w, mid[1] - math.cos(a) * w)
    return poly([(x, y), left, tip], fill) + poly([(x, y), right, tip], shade_of(fill, 0.8))


def star(x, y, outer, inner, points, fill, turn=-90):
    out = ""
    for i in range(points):
        a = math.radians(turn + 360 * i / points)
        b = math.radians(turn + 360 * (i + 0.5) / points)
        c = math.radians(turn + 360 * (i - 0.5) / points)
        tip = (x + math.cos(a) * outer, y + math.sin(a) * outer)
        left = (x + math.cos(c) * inner, y + math.sin(c) * inner)
        right = (x + math.cos(b) * inner, y + math.sin(b) * inner)
        out += poly([(x, y), left, tip], fill) + poly([(x, y), tip, right], shade_of(fill, 0.82))
    return out


def mound():
    return poly([(6, 37), (13, 32), (27, 32), (34, 37)], SOIL) + poly([(13, 32), (27, 32), (20, 37)], SOIL_DARK)


def head(shape, colour):
    """The grown part of a plant in bloom."""
    dark = shade_of(colour, 0.75)
    light = shade_of(colour, 1.2)
    if shape in ("daisy", "star"):
        points = 9 if shape == "daisy" else 6
        return star(20, 13, 10, 3.6 if shape == "star" else 5, points, colour) + circle(20, 13, 3, "#f3b833" if shape == "daisy" else "#3a2b50")
    if shape == "pompom":
        return star(20, 13, 10, 7, 11, colour) + star(20, 13, 6.5, 4.5, 8, light, turn=-70) + circle(20, 13, 2, dark)
    if shape == "cup":
        return (poly([(10, 8), (16, 12), (20, 6), (24, 12), (30, 8), (27, 20), (20, 23), (13, 20)], colour)
                + poly([(20, 6), (24, 12), (20, 23), (16, 12)], light) + circle(20, 17, 2, "#3a2b50"))
    if shape == "bell":
        return (poly([(14, 8), (26, 8), (30, 20), (25, 18), (20, 22), (15, 18), (10, 20)], colour)
                + poly([(20, 8), (26, 8), (25, 18), (20, 22)], dark) + circle(20, 23, 2.4, light))
    if shape == "lily":
        return star(20, 13, 11, 3.5, 6, colour, turn=-90) + star(20, 13, 6, 2.5, 3, light, turn=-30) + circle(20, 13, 2, "#e08a2f")
    if shape == "orchid":
        return (leaf(20, 15, -90, 11, colour) + leaf(20, 15, 160, 11, colour) + leaf(20, 15, 20, 11, colour)
                + poly([(16, 15), (24, 15), (20, 24)], light) + circle(20, 15, 2.4, "#7b2f6b"))
    if shape == "spike":
        out = line(20, 27, 20, 8, STEM)
        for i, y in enumerate((8, 12, 16, 20)):
            out += star(20 + (-3 if i % 2 else 3), y, 5, 2, 4, colour if i % 2 else light, turn=-45)
        return out
    if shape == "umbel":
        out = ""
        for x, y in ((10, 12), (20, 7), (30, 12), (15, 14), (25, 14)):
            out += line(20, 25, x, y, STEM, 1.4) + star(x, y, 4, 1.8, 5, colour)
        return out
    if shape == "fruit":
        out = leaf(20, 14, -150, 10, LEAF) + leaf(20, 14, -30, 10, LEAF)
        for x, y, r in ((13, 20, 6), (27, 18, 6.5), (21, 27, 5)):
            out += star(x, y, r, r * 0.92, 7, colour) + circle(x - 2, y - 2, 1.3, light)
        return out
    if shape == "pod":
        out = leaf(20, 20, -140, 13, LEAF) + leaf(20, 20, -40, 13, LEAF_DARK)
        for x, angle in ((14, 100), (21, 88), (28, 72)):
            out += leaf(x, 13, angle, 15, colour)
        return out
    if shape == "root":
        out = leaf(20, 22, -90, 16, LEAF) + leaf(20, 22, -125, 14, LEAF_DARK) + leaf(20, 22, -55, 14, LEAF_DARK)
        return out + poly([(12, 23), (28, 23), (20, 35)], colour) + poly([(20, 23), (28, 23), (20, 35)], dark)
    if shape == "rosette":
        out = ""
        for angle, length, fill in ((180, 16, dark), (0, 16, dark), (-145, 16, colour), (-35, 16, colour), (-112, 17, light), (-68, 17, light),
                                    (-90, 13, colour)):
            out += leaf(20, 29, angle, length, fill)
        return out
    if shape == "frill":
        out = ""
        for x, y, fill in ((12, 22, dark), (28, 22, dark), (16, 14, colour), (25, 13, light), (20, 21, colour)):
            out += line(20, 31, x, y, STEM, 1.6) + star(x, y, 7, 4.5, 7, fill)
        return out
    if shape == "rounds":
        out = ""
        for x, y in ((12, 21), (28, 21), (20, 10), (16, 28), (25, 27)):
            out += line(20, 33, x, y, STEM, 1.4) + star(x, y, 5.5, 5, 6, colour if y != 10 else light)
        return out
    if shape == "blades":
        out = ""
        for x, top in ((11, 14), (16, 7), (21, 11), (26, 6), (30, 15)):
            out += poly([(x - 2, 33), (x + 2, 33), (x + (x - 20) * 0.2, top)], LEAF if x % 2 else LEAF_DARK)
            out += star(x + (x - 20) * 0.2, top, 3.5, 2, 6, colour)
        return out
    if shape == "needle":
        out = ""
        for x, top in ((13, 9), (20, 5), (27, 10)):
            out += line(20, 33, x, top, STEM, 2)
            for t in (0.25, 0.45, 0.65, 0.85):
                px, py = 20 + (x - 20) * t, 33 + (top - 33) * t
                out += leaf(px, py, -160, 6, colour) + leaf(px, py, -20, 6, colour)
        return out + circle(13, 9, 2, "#b9a6e8") + circle(27, 10, 2, "#b9a6e8")
    if shape == "moss":
        out = ""
        for x, y, r in ((11, 29, 7), (22, 25, 9), (31, 30, 6), (17, 32, 6), (27, 33, 5)):
            out += star(x, y, r, r * 0.75, 7, colour if r > 6 else light)
        return out + circle(22, 17, 1.6, "#e7f2c0") + line(22, 25, 22, 17, STEM, 1)
    if shape == "fern":
        out = ""
        for tip_x, tip_y in ((7, 12), (20, 5), (33, 12)):
            out += line(20, 33, tip_x, tip_y, STEM, 1.6)
            for t in (0.35, 0.55, 0.75, 0.95):
                px, py = 20 + (tip_x - 20) * t, 33 + (tip_y - 33) * t
                out += leaf(px, py, -175, 7 * (1.2 - t), colour) + leaf(px, py, -5, 7 * (1.2 - t), dark)
        return out
    if shape == "coil":
        out = line(20, 33, 14, 25, STEM) + line(14, 25, 25, 18, STEM) + line(25, 18, 15, 11, STEM) + line(15, 11, 23, 6, STEM)
        for x, y, angle in ((14, 25, 180), (25, 18, 0), (15, 11, 200), (23, 6, -30), (19, 30, 20)):
            out += leaf(x, y, angle, 9, colour)
        return out
    if shape == "cap":
        return (poly([(16, 33), (24, 33), (23, 19), (17, 19)], "#e9e2cf") + poly([(7, 20), (12, 10), (20, 7), (28, 10), (33, 20)], colour)
                + poly([(20, 7), (28, 10), (33, 20), (20, 20)], dark) + circle(14, 15, 1.8, light) + circle(25, 14, 1.4, light))
    # sprig
    out = line(20, 33, 20, 8, STEM)
    for y, length in ((29, 12), (23, 11), (17, 9), (12, 7)):
        out += leaf(20, y, -160, length, colour) + leaf(20, y, -20, length, dark)
    return out + leaf(20, 9, -90, 6, light)


def plant(shape, colour, stage):
    """Stage 0 a seed, 1 a sprout, 2 in leaf, 3 in bloom."""
    body = mound()
    if stage <= 0:
        body += poly([(18, 30), (22, 29), (23, 32), (19, 33)], "#d9c39a")
    elif stage == 1:
        body += line(20, 33, 20, 25, STEM) + leaf(20, 25, -150, 7, LEAF) + leaf(20, 25, -30, 7, LEAF)
    elif stage == 2:
        body += line(20, 33, 20, 16, STEM)
        body += leaf(20, 28, -160, 12, LEAF) + leaf(20, 28, -20, 12, LEAF_DARK) + leaf(20, 21, -140, 10, LEAF_DARK) + leaf(20, 21, -40, 10, LEAF)
        body += leaf(20, 17, -90, 9, shade_of(colour, 1.0))
    else:
        low = shape in ("root", "rosette", "moss")
        if not low and shape not in ("frill", "rounds", "blades", "needle", "umbel", "fern", "coil", "cap"):
            body += line(20, 33, 20, 16, STEM) + leaf(20, 29, -165, 12, LEAF) + leaf(20, 29, -15, 12, LEAF_DARK)
        body += head(shape, colour)
    return OPEN + body + CLOSE


ICONS = {
    "lamp": (poly([(13, 14), (27, 14), (31, 26), (9, 26)], "#ffcf5c") + poly([(20, 14), (27, 14), (31, 26), (20, 26)], "#eaa93a")
             + circle(20, 30, 4, "#fff1c2") + line(20, 14, 20, 6, "#c9d3e6", 3) + line(14, 6, 26, 6, "#c9d3e6", 3)),
    "pipe": (poly([(4, 12), (26, 12), (26, 21), (4, 21)], "#6aa8d8") + poly([(19, 12), (28, 12), (28, 30), (19, 30)], "#4f8fc0")
             + poly([(16, 28), (31, 28), (31, 33), (16, 33)], "#8cc3ea") + poly([(10, 24), (14, 31), (10, 35), (6, 31)], "#9fe0ff")),
    "soil": (poly([(9, 14), (31, 14), (34, 34), (6, 34)], "#b98a58") + poly([(20, 14), (31, 14), (34, 34), (20, 34)], "#9a6f44")
             + poly([(13, 7), (27, 7), (31, 14), (9, 14)], "#d2a874") + poly([(12, 24), (28, 22), (27, 29), (13, 30)], "#5a3b24")),
    "vent": (poly([(6, 6), (34, 6), (34, 34), (6, 34)], "#8b97ad") + poly([(9, 9), (31, 9), (31, 31), (9, 31)], "#2b3348")
             + "".join(line(11, y, 29, y, "#b9c4d8", 2.6) for y in (13, 18, 23, 28))),
    "shade": (poly([(3, 19), (12, 8), (20, 5), (28, 8), (37, 19)], "#9a7fd1") + poly([(20, 5), (28, 8), (37, 19), (20, 19)], "#7a60b5")
              + line(20, 19, 20, 34, "#c9d3e6", 2.6) + line(13, 34, 27, 34, "#c9d3e6", 2.6)),
    # ornaments for the free decorate mode: looks only
    "rock": poly([(7, 33), (11, 20), (21, 15), (31, 22), (34, 33)], "#9aa3ae") + poly([(21, 15), (31, 22), (34, 33), (20, 33)], "#7c8591"),
    "bench": (poly([(5, 18), (35, 18), (35, 23), (5, 23)], "#c08a57") + poly([(5, 9), (35, 9), (35, 14), (5, 14)], "#a87445")
              + line(9, 23, 9, 34, "#6f7a8c", 3) + line(31, 23, 31, 34, "#6f7a8c", 3) + line(9, 14, 9, 18, "#6f7a8c", 3)
              + line(31, 14, 31, 18, "#6f7a8c", 3)),
    "urn": (poly([(12, 14), (28, 14), (25, 30), (15, 30)], "#c97b5a") + poly([(20, 14), (28, 14), (25, 30), (20, 30)], "#a95f42")
            + poly([(9, 10), (31, 10), (28, 14), (12, 14)], "#dc9270") + poly([(14, 30), (26, 30), (28, 34), (12, 34)], "#8d4f37")),
    "pebbles": "".join(star(x, y, r, r * 0.9, 7, c) for x, y, r, c in ((12, 27, 7, "#b8c0ca"), (24, 30, 6, "#8f98a5"), (27, 19, 5, "#cdbfae"),
                                                                       (16, 15, 4, "#a5aebb"))),
    "pool": (poly([(5, 26), (12, 15), (28, 14), (36, 24), (30, 34), (11, 34)], "#3f7fa8")
             + poly([(9, 26), (14, 19), (27, 18), (31, 25), (26, 30), (13, 31)], "#66b4d6") + line(14, 24, 22, 23, "#d7f3ff", 1.8)),
    "lantern": (line(20, 34, 20, 14, "#6f7a8c", 2.6) + poly([(13, 8), (27, 8), (24, 18), (16, 18)], "#ffd98a")
                + poly([(12, 6), (28, 6), (27, 8), (13, 8)], "#6f7a8c") + line(14, 34, 26, 34, "#6f7a8c", 3)),
}
ORNAMENTS = (("rock", "Rock"), ("bench", "Bench"), ("urn", "Urn"), ("pebbles", "Pebbles"), ("pool", "Little pool"), ("lantern", "Lantern"))
ORNAMENT_IDS = tuple(o[0] for o in ORNAMENTS)


def icon(name):
    return OPEN + ICONS[name] + CLOSE


def moss(lean):
    """The small maintenance robot; `lean` (-1 to 1) tilts its lamp toward the last thing that grew."""
    tilt = max(-1.0, min(1.0, lean)) * 22
    body = (poly([(12, 22), (28, 22), (30, 33), (10, 33)], "#8fa58a") + poly([(20, 22), (28, 22), (30, 33), (20, 33)], "#72886e")
            + circle(14, 34, 3.4, "#39414f") + circle(26, 34, 3.4, "#39414f") + circle(16, 26, 2, "#e7f6ff") + circle(24, 26, 2, "#e7f6ff"))
    lamp = (line(20, 22, 20, 12, "#c9d3e6", 2.4) + poly([(14, 8), (26, 8), (28, 14), (12, 14)], "#ffcf5c") + circle(20, 14.5, 3, "#fff1c2"))
    return OPEN + body + '<g transform="rotate(%.0f 20 22)">%s</g>' % (tilt, lamp) + CLOSE
