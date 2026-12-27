"""Grain Reading's geometry: what the face of a cut through a gently tapering log looks like. Pure Python, no DOM, no luck.

The log is a set of nested ring cones. The saw meets it at `angle` degrees to the log's length (90 straight across, 0 along), either through the
heart or to one side. A point (u, v) on the face lies on the ring of radius r where u*u + (d + v sin a)^2 = (r - taper v cos a)^2."""

import math

REACH = 70          # the face is drawn from v = -REACH to v = REACH
STEP = 2
TAPER = 0.3
SIDE = 0.45         # how far off the heart a side cut runs, as a share of the bark radius

TOOLS = {"bow": ("Bow saw", "fine straight slanted saw lines"), "circle": ("Circular saw", "wide curved saw arcs"),
         "axe": ("Axe", "V-shaped chop facets"), "plane": ("Plane", "a smooth face with two faint shaving lines")}
ANGLES = {"90": "Across (90°)", "45": "Half slant (45°)", "20": "Long slant (20°)", "0": "Along (0°)"}
OFFSETS = {"heart": "Through the heart", "side": "To one side"}


def _rhs(r, v, angle, d):
    a = math.radians(angle)
    ring = r - TAPER * v * math.cos(a)
    if ring <= 0:
        return -1.0
    return ring * ring - (d + v * math.sin(a)) ** 2


def _root(r, inside, outside, angle, d):
    for _ in range(30):
        middle = (inside + outside) / 2
        if _rhs(r, middle, angle, d) > 0:
            inside = middle
        else:
            outside = middle
    return inside


def segments(r, angle, d):
    """The stretches of the ring of radius r across the face: [(points on the right side from low v to high v, closed below, closed above)]."""
    out, current, closed_low = [], [], False
    before = None
    v = -REACH
    while v <= REACH:
        inside = _rhs(r, v, angle, d) > 0
        if inside:
            if not current and before is not None:
                current.append((0.0, _root(r, v, before, angle, d)))
                closed_low = True
            current.append((math.sqrt(_rhs(r, v, angle, d)), float(v)))
        elif current:
            current.append((0.0, _root(r, before, v, angle, d)))
            out.append((current, closed_low, True))
            current, closed_low = [], False
        before = v
        v += STEP
    if current:
        out.append((current, closed_low, False))
    return out


def _d(points):
    return "M" + " L".join("%.1f %.1f" % (x, -y) for x, y in points)


def ring_path(r, angle, d):
    """One ring as an SVG path: the right side up and the left side down, joined only where the ring really closes."""
    parts = []
    for right, low, high in segments(r, angle, d):
        left = [(-x, y) for x, y in reversed(right)]
        if high and low:
            parts.append(_d(right + left) + " Z")
        elif high:
            parts.append(_d(right + left))
        elif low:
            parts.append(_d(left + right))
        else:
            parts.append(_d(right) + " " + _d(left))
    return " ".join(parts)


def outline_path(radius, angle, d):
    parts = []
    for right, _, _ in segments(radius, angle, d):
        parts.append(_d(right + [(-x, y) for x, y in reversed(right)]) + " Z")
    return " ".join(parts)


def marks(tool):
    """The saw, axe or plane marks over the whole face (the page clips them to the outline)."""
    lines = []
    if tool == "bow":
        for y in range(-100, 101, 7):
            lines.append("M-75 %d L75 %d" % (y, y - 28))
    elif tool == "circle":
        for r in range(30, 241, 11):
            lines.append("M%d 90 A%d %d 0 0 1 -100 %d" % (-100 + r, r, r, 90 - r))
    elif tool == "axe":
        for row, y in enumerate(range(-70, 76, 18)):
            for x in range(-75 + (row % 2) * 10, 76, 21):
                lines.append("M%d %d L%d %d L%d %d" % (x, y, x + 7, y + 9, x + 14, y))
    else:
        lines.append("M-40 -75 C-25 -20 -52 20 -30 75")
        lines.append("M28 -75 C45 -25 15 30 36 75")
    return lines


def face(wood, tool, angle, offset):
    """Everything the page draws for one cut. `wood` is {"rings": [radius...], "bark": radius}."""
    degrees = int(angle)
    d = 0.0 if offset == "heart" or degrees == 90 else SIDE * wood["bark"]   # across the log every run looks alike
    return {"tool": tool, "outline": outline_path(wood["bark"], degrees, d),
            "rings": [ring_path(r, degrees, d) for r in wood["rings"]], "marks": marks(tool)}


def words(tool, angle, offset):
    """The same face in words, for anyone who would rather read it than look."""
    low = offset == "side"
    if angle == "90":
        shape = "round, closed rings around a middle in the centre"
    elif angle == "45":
        shape = "closed egg-shaped rings, a little taller than wide, " + ("sitting low" if low else "around the centre")
    elif angle == "20":
        shape = "very long narrow rings that run off the bottom, " + ("sitting low" if low else "around the centre")
    else:
        shape = "pointed arches nested one inside another" if low else "nearly straight lines that draw together toward the top"
    return "%s; %s." % (shape[0].upper() + shape[1:], TOOLS[tool][1])
