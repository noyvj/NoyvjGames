"""Pattern Match -- the sky map: one star per tape, lit when its tape is cleared. A facet-lit low-poly sky, drawn as SVG text.

A lit star is a bigger eight-point shape and a dim one a small diamond, so the difference is never colour alone."""

W, H = 360, 130
COLUMNS = 6


def _place(chapter, number):
    """A fixed, slightly uneven spot for each tape: chapters are columns, numbers go down."""
    x = 30 + chapter * (W - 60) / (COLUMNS - 1) + ((number * 37 + chapter * 11) % 19 - 9)
    y = 14 + (number - 1) * 20 + ((chapter * 23 + number * 7) % 9 - 4)
    return round(x, 1), round(y, 1)


def _star(x, y, lit):
    if lit:
        points = [(0, -7), (2, -2), (7, 0), (2, 2), (0, 7), (-2, 2), (-7, 0), (-2, -2)]
    else:
        points = [(0, -3), (3, 0), (0, 3), (-3, 0)]
    path = " ".join("%g,%g" % (round(x + dx, 1), round(y + dy, 1)) for dx, dy in points)
    return '<polygon class="%s" points="%s"/>' % ("pm-star lit" if lit else "pm-star", path)


def sky_svg(chapters, cleared, label):
    """`chapters` is tapes.CHAPTERS."""
    parts = ['<svg class="pm-sky" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, H, label)]
    for c, chapter in enumerate(chapters):
        spots = [_place(c, t["number"]) for t in chapter["tapes"]]
        for (a, ta), (b, tb) in zip(zip(spots, chapter["tapes"]), zip(spots[1:], chapter["tapes"][1:])):
            if ta["id"] in cleared and tb["id"] in cleared:
                parts.append('<line class="pm-link" x1="%g" y1="%g" x2="%g" y2="%g"/>' % (a[0], a[1], b[0], b[1]))
        for spot, tape in zip(spots, chapter["tapes"]):
            parts.append(_star(spot[0], spot[1], tape["id"] in cleared))
    parts.append("</svg>")
    return "".join(parts)
