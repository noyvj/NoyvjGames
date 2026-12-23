"""Zero-G Shift -- the bay drawn as one SVG string by the engine, so the markup is unit-tested and the page only inserts it.

Nothing here decides a rule: it draws a position the rules produced. No state is told by colour alone. A crate has its own SHAPE and a
LETTER (circle A, square B, triangle C, diamond D); its pad is a dashed outline of the same shape with the same letter; a docked crate
carries a tick; a hatch has slats and a dashed edge, a bumper a zig-zag spring, a post is a round pillar, a closed airlock door is a
striped bar and an open one a dashed gap.
"""

import rules

U = 56                      # one cell, in SVG units
PAD = 6
HALF = U // 2
LETTERS = rules.KIND_LETTERS
SHAPES = rules.KIND_SHAPES


def esc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _pts(points):
    return " ".join("%s,%s" % (x, y) for x, y in points)


def shape(kind, scale=1.0, cls=""):
    """One crate or pad outline in a 56 x 56 cell, centred, as a single SVG element."""
    c = HALF
    r = 17 * scale
    if kind == 0:
        return '<circle class="%s" cx="%d" cy="%d" r="%.1f"/>' % (cls, c, c, r)
    if kind == 1:
        return '<rect class="%s" x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="4"/>' % (cls, c - r, c - r, 2 * r, 2 * r)
    if kind == 2:
        pts = [(c, c - 19 * scale), (c + 20 * scale, c + 17 * scale), (c - 20 * scale, c + 17 * scale)]
    else:
        pts = [(c, c - 21 * scale), (c + 21 * scale, c), (c, c + 21 * scale), (c - 21 * scale, c)]
    return '<polygon class="%s" points="%s" stroke-linejoin="round"/>' % (cls, _pts([(round(x, 1), round(y, 1)) for x, y in pts]))


def _letter(kind, cls):
    y = 36 if kind == 2 else 34
    return '<text class="%s" x="28" y="%d" text-anchor="middle">%s</text>' % (cls, y, LETTERS[kind])


def crate_glyph(kind, docked=False):
    out = shape(kind, 1.0, "zg-crate-body zg-crate-%s" % LETTERS[kind].lower()) + _letter(kind, "zg-crate-letter")
    if docked:
        out += '<path class="zg-tick" d="M40 12 L45 18 L53 6" fill="none"/>'
    return out


def icon(kind):
    """A small standalone crate icon (for lists and the legend)."""
    return '<svg class="zg-icon" viewBox="0 0 56 56" aria-hidden="true" focusable="false">%s</svg>' % crate_glyph(kind)


def pad_glyph(kind):
    return shape(kind, 1.18, "zg-pad-outline") + _letter(kind, "zg-pad-letter")


def player_glyph():
    return ('<circle class="zg-suit" cx="28" cy="28" r="17"/><rect class="zg-visor" x="17" y="20" width="22" height="12" rx="6"/>'
            '<rect class="zg-jet" x="8" y="26" width="6" height="12" rx="2"/><rect class="zg-jet" x="42" y="26" width="6" height="12" rx="2"/>'
            '<path class="zg-suit-mark" d="M21 41 L28 46 L35 41"/>')


def _wall(x, y):
    return ('<g class="zg-wall"><rect x="%d" y="%d" width="%d" height="%d" rx="3"/><path d="M%d %d L%d %d M%d %d L%d %d M%d %d L%d %d"/></g>' % (
        x + 2, y + 2, U - 4, U - 4, x + 8, y + 40, x + 40, y + 8, x + 16, y + 50, x + 50, y + 16, x + 6, y + 24, x + 24, y + 6))


def _post(x, y):
    return ('<g class="zg-post" transform="translate(%d %d)"><circle class="zg-post-base" cx="28" cy="28" r="17"/>'
            '<circle class="zg-post-ring" cx="28" cy="28" r="10"/><circle class="zg-post-core" cx="28" cy="28" r="4"/></g>' % (x, y))


def _hatch(x, y):
    return ('<g class="zg-hatch" transform="translate(%d %d)"><rect class="zg-hatch-frame" x="5" y="5" width="46" height="46" rx="5"/>'
            '<path class="zg-hatch-slat" d="M10 17 H46 M10 28 H46 M10 39 H46"/></g>' % (x, y))


def _bumper(x, y):
    return ('<g class="zg-bumper" transform="translate(%d %d)"><rect class="zg-bumper-body" x="6" y="6" width="44" height="44" rx="14"/>'
            '<path class="zg-bumper-spring" d="M14 28 L20 18 L26 38 L32 18 L38 38 L42 28" fill="none"/></g>' % (x, y))


def _door(x, y, kind, is_open):
    letter = '<text class="zg-door-letter" x="28" y="33" text-anchor="middle">%s</text>' % LETTERS[kind]
    if is_open:
        return ('<g class="zg-door zg-door-open" transform="translate(%d %d)"><rect class="zg-door-gap" x="5" y="5" width="46" height="46" rx="5"/>'
                '<path class="zg-door-jamb" d="M8 8 V48 M48 8 V48"/>%s</g>' % (x, y, letter))
    return ('<g class="zg-door zg-door-shut" transform="translate(%d %d)"><rect class="zg-door-bar" x="5" y="5" width="46" height="46" rx="5"/>'
            '<path class="zg-door-stripe" d="M10 46 L46 10 M10 32 L32 10 M24 46 L46 24"/>%s</g>' % (x, y, letter))


def _arrow(d, cx, cy):
    """A triangle pointing the way `d` goes, centred on a point."""
    dx, dy = rules.DELTA[d]
    tip = (cx + dx * 15, cy + dy * 15)
    a = (cx - dx * 9 - dy * 11, cy - dy * 9 + dx * 11)
    b = (cx - dx * 9 + dy * 11, cy - dy * 9 - dx * 11)
    return '<polygon class="zg-ghost-arrow" points="%s" stroke-linejoin="round"/>' % _pts([(round(p[0], 1), round(p[1], 1)) for p in (tip, a, b)])


def _centre(bay, cell):
    x, y = bay.xy(cell)
    return PAD + x * U + HALF, PAD + y * U + HALF


def ghost_svg(bay, state, ghost):
    """The hint drawn over the bay: rung 2 is an arrow and a dotted frame on you, rung 3 the whole path of your stops with numbers."""
    if not ghost:
        return ""
    player = state[0]
    out = ['<g class="zg-ghost" pointer-events="none">']
    x, y = _centre(bay, player)
    out.append('<rect class="zg-ghost-frame" x="%d" y="%d" width="%d" height="%d" rx="9"/>' % (x - 25, y - 25, 50, 50))
    path = ghost.get("path") or []
    if len(path) > 1:
        pts = [_centre(bay, c) for c in path]
        out.append('<polyline class="zg-ghost-path" fill="none" points="%s"/>' % _pts(pts))
        for n, (px, py) in enumerate(pts[1:], start=1):
            out.append('<circle class="zg-ghost-dot" cx="%d" cy="%d" r="9"/><text class="zg-ghost-num" x="%d" y="%d" text-anchor="middle" dominant-baseline="central">%d</text>' % (
                px, py, px, py, n))
    if ghost.get("first"):
        out.append(_arrow(ghost["first"], x, y))
    out.append("</g>")
    return "".join(out)


def bay_svg(bay, state, label="", ghost=None):
    """The whole bay as one SVG string for `state` (a position). `ghost` is {"first": a direction, "path": [cells]} or None."""
    width, height = PAD * 2 + bay.w * U, PAD * 2 + bay.h * U
    out = ['<svg class="zg-bay" viewBox="0 0 %d %d" role="img" aria-label="%s" focusable="false">' % (width, height, esc(label))]
    door_open = bay.door_open(state[1])
    door_kind = bay.door_kind
    for i in range(bay.cells):
        x, y = PAD + (i % bay.w) * U, PAD + (i // bay.w) * U
        t, g = bay.terr[i], bay.glyph[i]
        if t == rules.WALL and g == "#":
            out.append(_wall(x, y))
            continue
        out.append('<rect class="zg-cell" x="%d" y="%d" width="%d" height="%d"/>' % (x, y, U, U))
        if g == rules.POST:
            out.append(_post(x, y))
        elif t == rules.HATCH:
            out.append(_hatch(x, y))
        elif t == rules.BUMPER:
            out.append(_bumper(x, y))
        elif t == rules.DOOR:
            out.append(_door(x, y, door_kind, door_open))
        elif t == rules.PAD:
            out.append('<g class="zg-pad" transform="translate(%d %d)">%s</g>' % (x, y, pad_glyph(bay.pad_kind[i])))
    for crate in state[1]:
        cell = crate & rules.MASK
        x, y = PAD + (cell % bay.w) * U, PAD + (cell // bay.w) * U
        docked = bay.docked(crate)
        out.append('<g class="zg-crate%s" data-cell="%d" data-kind="%s" transform="translate(%d %d)">%s</g>' % (
            " docked" if docked else "", cell, LETTERS[crate >> rules.SHIFT], x, y, crate_glyph(crate >> rules.SHIFT, docked)))
    px, py = PAD + (state[0] % bay.w) * U, PAD + (state[0] // bay.w) * U
    out.append('<g class="zg-player" data-cell="%d" transform="translate(%d %d)">%s</g>' % (state[0], px, py, player_glyph()))
    out.append(ghost_svg(bay, state, ghost))
    out.append("</svg>")
    return "".join(out)
