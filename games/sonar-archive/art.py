"""Sonar Archive -- every picture is SVG built here from a contact's squares: a soft body for a creature, riveted plates for a wreck. The
colours are CSS classes (and one hue per species), so both themes and high contrast work."""

import seed

CELL = 20


def _neighbours(cell, cells):
    x, y = cell
    return [(dx, dy) for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)) if (x + dx, y + dy) in cells]


def _edges(cells):
    """(x, y, dx, dy) for every side of a square that faces open water."""
    return [(x, y, dx, dy) for x, y in sorted(cells) for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)) if (x + dx, y + dy) not in cells]


def _body(cells, pad, radius):
    out = []
    for x, y in sorted(cells):
        out.append('<rect x="%g" y="%g" width="%g" height="%g" rx="%g"/>' % (x * CELL + pad, y * CELL + pad, CELL - 2 * pad, CELL - 2 * pad, radius))
        for dx, dy in _neighbours((x, y), cells):
            if dx + dy > 0:
                out.append('<rect x="%g" y="%g" width="%g" height="%g"/>' % (x * CELL + pad + dx * CELL / 2, y * CELL + pad + dy * CELL / 2,
                                                                            CELL - 2 * pad, CELL - 2 * pad))
    for x, y in sorted(cells):
        if all(c in cells for c in ((x + 1, y), (x, y + 1), (x + 1, y + 1))):
            out.append('<rect x="%g" y="%g" width="%g" height="%g"/>' % (x * CELL + CELL / 2, y * CELL + CELL / 2, CELL, CELL))
    return "".join(out)


def _creature(cells, rng):
    edges = _edges(cells)
    out = []
    for x, y, dx, dy in rng.sample(edges, min(len(edges), 3 + rng.below(4))):
        cx, cy = x * CELL + CELL / 2 + dx * 8, y * CELL + CELL / 2 + dy * 8
        bend = rng.below(9) - 4
        out.append('<path class="tendril" d="M%g %g q%g %g %g %g"/>' % (cx, cy, dx * 5 + dy * bend, dy * 5 + dx * bend, dx * 8, dy * 8))
    out.append('<g class="body">%s</g>' % _body(cells, 2, 8))
    order = rng.shuffled(sorted(cells))
    ex, ey = order[0]
    pairs = 1 + rng.below(2)
    for k in range(pairs):
        cx, cy = ex * CELL + CELL / 2, ey * CELL + CELL / 2 - 3 + k * 6
        for side in (-4, 4):
            out.append('<circle class="eye" cx="%g" cy="%g" r="%g"/><circle class="pupil" cx="%g" cy="%g" r="1"/>'
                       % (cx + side, cy, 2.6 - k * 0.6, cx + side, cy))
    for x, y in order[1:]:
        if rng.below(2):
            out.append('<circle class="lamp" cx="%g" cy="%g" r="%g"/>' % (x * CELL + 6 + rng.below(9), y * CELL + 6 + rng.below(9), 1.2 + rng.below(3) * 0.6))
        else:
            out.append('<path class="line" d="M%g %g q4 -4 8 0"/>' % (x * CELL + 6, y * CELL + 11 + rng.below(4)))
    return "".join(out)


def _wreck(cells, rng):
    out = ['<g class="hull">%s</g>' % _body(cells, 2.5, 3)]
    order = rng.shuffled(sorted(cells))
    mx, my = order[0]
    lean = rng.below(11) - 5
    out.append('<path class="mast" d="M%g %g l%g %g m-5 3 l12 -2"/>' % (mx * CELL + 10, my * CELL + 14, lean, -12))
    for i, (x, y) in enumerate(order[1:]):
        if i == 0:
            out.append('<circle class="port lit" cx="%g" cy="%g" r="3"/>' % (x * CELL + 10, y * CELL + 10))
        elif i % 2:
            out.append('<circle class="port" cx="%g" cy="%g" r="2.6"/>' % (x * CELL + 10, y * CELL + 10))
        else:
            out.append('<path class="line" d="M%g %g l5 4 l-2 4 l6 3"/>' % (x * CELL + 5, y * CELL + 4))
    for x, y in sorted(cells):
        out.append('<circle class="rivet" cx="%g" cy="%g" r="0.9"/><circle class="rivet" cx="%g" cy="%g" r="0.9"/>'
                   % (x * CELL + 5, y * CELL + 5, x * CELL + 15, y * CELL + 15))
    return "".join(out)


def _hue(sid, kind):
    value = sum((i + 1) * ord(c) for i, c in enumerate(sid))
    return (150 + value % 180) if kind == "creature" else (20 + value % 35)


def _figure(sp, cells):
    cells = set(cells)
    rng = seed.Rng("SONARART-" + sp["id"])
    inner = _creature(cells, rng) if sp["kind"] == "creature" else _wreck(cells, rng)
    return '<g class="%s" style="--h:%d">%s</g>' % (sp["kind"], _hue(sp["id"], sp["kind"]), inner)


def portrait(sp, cells, label):
    w = max(x for x, _y in cells) + 1
    h = max(y for _x, y in cells) + 1
    return ('<svg class="portrait" viewBox="-10 -10 %d %d" role="img" aria-label="%s">%s</svg>'
            % (w * CELL + 20, h * CELL + 20, label, _figure(sp, cells)))


def outline(cells, label):
    """The sonar signature: the outline only, which is all that is known before filing."""
    w = max(x for x, _y in cells) + 1
    h = max(y for _x, y in cells) + 1
    boxes = "".join('<rect x="%d" y="%d" width="18" height="18" rx="4"/>' % (x * CELL + 1, y * CELL + 1) for x, y in cells)
    return ('<svg class="outline" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s">%s</svg>'
            % (w * CELL, h * CELL, w * 12, h * 12, label, boxes))


def sea_map(n, contacts, label):
    """The filed chart: every contact drawn where it lies."""
    side = n * CELL
    grid = "".join('<path class="grid" d="M%d 0V%d M0 %dH%d"/>' % (i * CELL, side, i * CELL, side) for i in range(n + 1))
    figures = "".join(_figure(sp, [(c % n, c // n) for c in range(n * n) if mask >> c & 1]) for sp, mask in contacts)
    return '<svg class="sea-map" viewBox="0 0 %d %d" role="img" aria-label="%s">%s%s</svg>' % (side, side, label, grid, figures)
