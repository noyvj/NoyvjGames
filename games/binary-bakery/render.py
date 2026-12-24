"""Binary Bakery -- the drawings, as SVG text built in code: a tray with its stack of buns, and the little counter with the bell and the warm drawer.
Colours come from CSS classes so both themes work; a tray that is on is filled and solid, a tray that is off is empty and dashed, and the words On and Off
are always on the switch under it."""

BOX_BUNS = 8       # trays bigger than eight buns are drawn as boxes of eight


def _poly(points, cls):
    return '<polygon class="%s" points="%s"/>' % (cls, " ".join("%g,%g" % p for p in points))


def _bun(x, y, on):
    """A small faceted bun whose base sits at (x, y)."""
    if not on:
        return '<path class="bk-ghost" d="M%g %g q5 -10 11 0 z"/>' % (x, y)
    return (_poly([(x, y), (x + 1.5, y - 4), (x + 5.5, y - 6), (x + 9.5, y - 4), (x + 11, y)], "bk-bun")
            + _poly([(x + 1.5, y - 4), (x + 5.5, y - 6), (x + 6, y - 2.5)], "bk-bun-light"))


def _box(x, y, on):
    if not on:
        return '<rect class="bk-ghost" x="%g" y="%g" width="11" height="7"/>' % (x, y - 7)
    return (_poly([(x, y), (x, y - 6), (x + 11, y - 6), (x + 11, y)], "bk-box")
            + _poly([(x, y - 6), (x + 2, y - 8), (x + 9, y - 8), (x + 11, y - 6)], "bk-box-light"))


def stack(size):
    """(what is drawn, how many): single buns up to eight, then boxes that hold eight buns each."""
    if size <= BOX_BUNS or size % BOX_BUNS:
        return ("bun", size)
    return ("box", size // BOX_BUNS)


def tray_svg(size, on):
    kind, count = stack(size)
    draw = _bun if kind == "bun" else _box
    per_line, lines = 4, (count + 3) // 4
    step = min(11.0, 44.0 / max(1, lines))
    out = []
    for i in range(count):
        line, column = divmod(i, per_line)
        in_line = min(per_line, count - line * per_line)
        x = 30 - in_line * 6.5 + column * 13 + 1
        out.append(draw(x, 50 - line * step, on))
    tray = _poly([(2, 50), (58, 50), (52, 58), (8, 58)], "bk-tray" if on else "bk-tray bk-off")
    return ('<svg class="bk-trayart" viewBox="0 6 60 54" aria-hidden="true" focusable="false">%s%s</svg>') % (tray, "".join(out))


def counter_svg(done, label):
    """The counter banner: the oven window, the bell and the warm drawer. `done` lights the oven and opens the drawer."""
    glow = "bk-fire" if done else "bk-cold"
    parts = [
        _poly([(0, 62), (320, 62), (320, 80), (0, 80)], "bk-floor"),
        _poly([(14, 62), (14, 14), (30, 4), (92, 4), (108, 14), (108, 62)], "bk-oven"),
        _poly([(14, 14), (30, 4), (92, 4), (108, 14)], "bk-oven-light"),
        _poly([(30, 46), (30, 24), (40, 18), (82, 18), (92, 24), (92, 46)], glow),
        _poly([(140, 40), (306, 40), (300, 50), (146, 50)], "bk-counter-top"),
        _poly([(146, 50), (300, 50), (296, 76), (150, 76)], "bk-counter"),
        _poly([(170, 40), (174, 28), (184, 22), (194, 28), (198, 40)], "bk-bell"),
        '<circle class="bk-bell-top" cx="184" cy="20" r="3"/>',
        _poly([(222, 56), (282, 56), (280, 68), (224, 68)], "bk-fire" if done else "bk-drawer"),
    ]
    if done:
        parts.append('<path class="bk-ring" d="M162 30 q-6 -8 0 -16 M206 30 q6 -8 0 -16"/>')
        parts.append(_bun(232, 58, True) + _bun(246, 58, True) + _bun(260, 58, True))
    return ('<svg class="bk-counter-art" viewBox="0 0 320 80" role="img" aria-label="%s">%s</svg>') % (label, "".join(parts))
