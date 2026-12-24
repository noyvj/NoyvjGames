"""Loadout Lab -- the pictures: a faceted low-poly icon for every part and the little rover a build makes. Every picture also carries its name in words,
so nothing is told by colour or shape alone."""

from parts import PARTS, SLOTS

# Two shades for each part: (light face, dark face).
TONES = (("#ff9b6a", "#b4532d"), ("#7fd1ff", "#2f6f99"), ("#ffd66b", "#a8801f"), ("#c59cff", "#6e4aa8"), ("#9ff0e0", "#2e8a7a"),
         ("#b6c2cf", "#57687a"))


def _poly(points, fill):
    return '<polygon points="%s" fill="%s"/>' % (" ".join("%g,%g" % p for p in points), fill)


def _facets(points, light, dark, cx, cy):
    """A faceted shape: one triangle per edge, light on the upper left and dark on the lower right."""
    out = []
    for i, a in enumerate(points):
        b = points[(i + 1) % len(points)]
        lit = (a[0] + b[0]) / 2 + (a[1] + b[1]) / 2 < cx + cy
        out.append(_poly((a, b, (cx, cy)), light if lit else dark))
    outline = " ".join("%g,%g" % p for p in points)
    return "".join(out) + '<polygon points="%s" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/>' % outline


CORES = (
    ((24, 5), (38, 22), (32, 42), (16, 42), (10, 22)),
    ((24, 4), (41, 14), (41, 34), (24, 44), (7, 34), (7, 14)),
    ((24, 4), (36, 16), (44, 32), (24, 44), (4, 32), (12, 16)),
    ((14, 6), (34, 6), (44, 24), (34, 42), (14, 42), (4, 24)),
    ((24, 3), (30, 18), (45, 24), (30, 30), (24, 45), (18, 30), (3, 24), (18, 18)),
    ((12, 8), (36, 8), (42, 40), (6, 40)),
)
DRIVES = (
    ((4, 24), (18, 14), (44, 18), (44, 30), (18, 34)),
    ((10, 14), (38, 14), (46, 26), (38, 38), (10, 38), (2, 26)),
    ((8, 40), (20, 8), (28, 8), (40, 40), (30, 40), (24, 22), (18, 40)),
    ((6, 18), (26, 18), (26, 8), (38, 8), (38, 18), (44, 18), (44, 36), (6, 36)),
    ((4, 30), (14, 20), (34, 20), (44, 30), (36, 34), (12, 34)),
    ((14, 10), (34, 10), (42, 24), (34, 38), (14, 38), (6, 24)),
)
FRAMES = (
    ((6, 20), (42, 16), (44, 24), (6, 30)),
    ((8, 10), (40, 10), (40, 38), (8, 38)),
    ((4, 34), (14, 14), (20, 26), (26, 10), (32, 24), (40, 12), (44, 34)),
    ((24, 4), (42, 12), (38, 36), (24, 44), (10, 36), (6, 12)),
    ((24, 4), (44, 36), (24, 30), (4, 36)),
    ((6, 12), (42, 12), (34, 22), (42, 34), (6, 34), (14, 22)),
)
TOOLS = (
    ((8, 40), (12, 24), (6, 10), (16, 6), (22, 18), (32, 6), (42, 10), (34, 24), (20, 28), (16, 42)),
    ((24, 24), (30, 4), (40, 12), (28, 22), (44, 34), (34, 42), (24, 28), (8, 40), (4, 28), (20, 22), (10, 8), (20, 4)),
    ((10, 6), (38, 6), (38, 16), (28, 18), (28, 34), (36, 42), (12, 42), (20, 34), (20, 18), (10, 16)),
    ((24, 4), (38, 10), (44, 24), (38, 38), (24, 44), (10, 38), (4, 24), (10, 10)),
    ((14, 4), (34, 4), (30, 18), (42, 42), (6, 42), (18, 18)),
    ((8, 10), (30, 6), (26, 20), (42, 20), (18, 44), (22, 28), (6, 28)),
)
SHAPES = {"core": CORES, "drive": DRIVES, "frame": FRAMES, "tool": TOOLS}


def _centre(points):
    return (round(sum(p[0] for p in points) / len(points), 1), round(sum(p[1] for p in points) / len(points), 1))


def icon(slot, n):
    light, dark = TONES[n]
    points = SHAPES[slot][n]
    cx, cy = _centre(points)
    return '<svg class="icon" viewBox="0 0 48 48" aria-hidden="true" focusable="false">%s</svg>' % _facets(points, light, dark, cx, cy)


def icons():
    return {PARTS[slot][n]["id"]: icon(slot, n) for slot in SLOTS for n in range(len(PARTS[slot]))}


def _placed(slot, n, x, y, scale):
    light, dark = TONES[n]
    points = tuple((round(x + px * scale, 1), round(y + py * scale, 1)) for px, py in SHAPES[slot][n])
    cx, cy = _centre(points)
    return '<g class="part part-%s">%s</g>' % (slot, _facets(points, light, dark, cx, cy))


def rover(code, label):
    """The build as a little robot on its bench: frame in the middle, core on top, drive below, tool in front. Empty slots are dashed outlines."""
    out = ['<svg class="rover-art" viewBox="0 0 160 120" role="img" aria-label="%s">' % label.replace("&", "&amp;").replace('"', "&quot;")]
    out.append('<path class="bench" d="M6 112 H154" stroke="currentColor" stroke-width="2" fill="none"/>')
    spots = (("frame", 2, 38, 30, 1.7), ("drive", 1, 46, 68, 1.45), ("core", 0, 56, 6, 1.0), ("tool", 3, 108, 36, 1.0))
    for slot, at, x, y, scale in spots:
        if code[at] == "-":
            out.append('<rect class="empty-slot" x="%g" y="%g" width="%g" height="%g" rx="6" fill="none" stroke="currentColor" stroke-dasharray="4 4"/>'
                       % (x + 4 * scale, y + 6 * scale, 40 * scale, 30 * scale))
        else:
            out.append(_placed(slot, int(code[at]), x, y, scale))
    out.append("</svg>")
    return "".join(out)
