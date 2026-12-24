"""Fog Rescue -- the drawings, as SVG text built here from the game's own data (never from anything typed). The page puts them in with innerHTML.

The board is w x h tiles of 100 units each: ground, paths, the lit pool round the lantern, the cabin, faceted trees and drifting fog. Lanterns and
creatures are not part of it: the page lays real buttons and labelled figures over it."""

T = 100


def _hash(a, b):
    """A steady jitter for tree shapes: the same tile always draws the same tree."""
    return (a * 73 + b * 151 + a * b * 37) % 100


def _poly(points, cls):
    return '<polygon class="%s" points="%s"/>' % (cls, " ".join("%d,%d" % p for p in points))


def _tree(c, r):
    out = []
    for n, (dx, dy, size) in enumerate(((28, 62, 30), (70, 48, 36), (46, 86, 26))):
        j = _hash(c + n, r + 3 * n)
        x, y, s = c * T + dx + j % 9 - 4, r * T + dy + j % 7 - 3, size + j % 8
        out.append(_poly([(x, y - s), (x - s * 0.6, y + 6), (x, y + 6)], "tree-l"))
        out.append(_poly([(x, y - s), (x, y + 6), (x + s * 0.6, y + 6)], "tree-r"))
    return "".join(out)


def _cabin(c, r):
    x, y = c * T, r * T
    return ('<g class="cabin">' + _poly([(x + 8, y + 40), (x + 50, y + 8), (x + 92, y + 40)], "roof") +
            '<rect class="wall" x="%d" y="%d" width="68" height="50"/>' % (x + 16, y + 40) +
            '<rect class="window" x="%d" y="%d" width="14" height="14"/>' % (x + 24, y + 50) +
            '<rect class="window" x="%d" y="%d" width="14" height="14"/>' % (x + 62, y + 50) +
            '<rect class="door" x="%d" y="%d" width="18" height="28"/></g>' % (x + 41, y + 62))


def board_svg(wood, flame, label):
    w, h = wood.w * T, wood.h * T
    parts = ['<svg class="board-svg" viewBox="0 0 %d %d" role="img" aria-label="%s" preserveAspectRatio="none">' % (w, h, label),
             '<rect class="ground" width="%d" height="%d"/>' % (w, h)]
    for cell in sorted(wood.open):
        r, c = wood.rc(cell)
        parts.append('<rect class="path" x="%d" y="%d" width="84" height="84" rx="26"/>' % (c * T + 8, r * T + 8))
        for other in wood.near[cell]:
            if other > cell:
                rr, cc = wood.rc(other)
                if rr == r:
                    parts.append('<rect class="path" x="%d" y="%d" width="40" height="60"/>' % (c * T + 80, r * T + 20))
                else:
                    parts.append('<rect class="path" x="%d" y="%d" width="60" height="40"/>' % (c * T + 20, r * T + 80))
    for cell in wood.lit_cells(flame):
        r, c = wood.rc(cell)
        parts.append('<rect class="lit-tile" x="%d" y="%d" width="88" height="88" rx="24"/>' % (c * T + 6, r * T + 6))
    fr, fc = wood.rc(wood.lanterns[flame])
    parts.append('<circle class="glow" cx="%d" cy="%d" r="130"/>' % (fc * T + 50, fr * T + 50))
    cr, cc = wood.rc(wood.cabin)
    parts.append(_cabin(cc, cr))
    for r in range(wood.h):
        for c in range(wood.w):
            if r * wood.w + c not in wood.open:
                parts.append(_tree(c, r))
    for n in range(4):
        j = _hash(n + wood.w, n * 5 + wood.h)
        parts.append('<ellipse class="fog fog-%d" cx="%d" cy="%d" rx="%d" ry="%d"/>' %
                     (n % 2, (j * 7 + n * w // 4) % w, (j * 3 + n * h // 4) % h, w // 3, T // 2 + j % 30))
    parts.append("</svg>")
    return "".join(parts)


ICONS = {
    "fawn": '<path d="M9 30V20l4-3h10l3-7V6l2 3 3-3-1 5 3 3-5 1-2 9v10h-2v-8H15v10h-2z"/>',
    "traveller": '<circle cx="18" cy="8" r="5"/><path d="M12 15h12l3 12h-4v8h-3v-8h-4v8h-3v-8H9z"/><path d="M29 12h2v23h-2z"/>',
    "owl": '<path d="M8 6l6 4h8l6-4-1 9c3 3 4 6 4 9 0 7-6 10-13 10S5 31 5 24c0-3 1-6 4-9z"/><circle class="eye" cx="13" cy="18" r="3"/>'
           '<circle class="eye" cx="23" cy="18" r="3"/>',
    "fox": '<path d="M4 8l8 5h12l8-5-3 14-11 12-11-12z"/><circle class="eye" cx="13" cy="19" r="2"/><circle class="eye" cx="23" cy="19" r="2"/>',
    "lamb": '<circle cx="11" cy="19" r="6"/><circle cx="18" cy="14" r="7"/><circle cx="25" cy="19" r="6"/><circle cx="18" cy="22" r="8"/>'
            '<path d="M12 27h3v7h-3zM22 27h3v7h-3z"/><circle cx="31" cy="12" r="4"/>',
}


def icon(kind):
    return '<svg class="icon icon-%s" viewBox="0 0 36 36" aria-hidden="true" focusable="false">%s</svg>' % (kind, ICONS[kind])


def forest_svg(chapters, cleared, label):
    """The wall map: one winding path per chapter; each cleared wood lights its stretch and its lamp."""
    parts = ['<svg class="forest-map" viewBox="0 0 360 %d" role="img" aria-label="%s">' % (len(chapters) * 52 + 16, label)]
    for i, chapter in enumerate(chapters):
        y = 34 + i * 52
        points = [(22 + n * 45, y + (10 if (n + i) % 2 else -10)) for n in range(len(chapter["woods"]))]
        for n, data in enumerate(chapter["woods"]):
            lit = " lit" if data["id"] in cleared else ""
            if n:
                parts.append('<line class="trail%s" x1="%d" y1="%d" x2="%d" y2="%d"/>' % ((lit,) + points[n - 1] + points[n]))
            parts.append('<circle class="lamp%s" cx="%d" cy="%d" r="%d"/>' % ((lit,) + points[n] + (7 if lit else 4,)))
    parts.append("</svg>")
    return "".join(parts)
