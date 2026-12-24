"""Circuit Playground -- the drawn part symbols, as SVG in a 120 by 110 cell with the ends at (16, 55) and (104, 55). Flat, faceted shapes;
every state also has a shape (rays, a lever, a filled or empty gap) so nothing rests on colour."""

import parts


def line(x1, y1, x2, y2, cls="cp-lead"):
    return '<line class="%s" x1="%g" y1="%g" x2="%g" y2="%g"/>' % (cls, x1, y1, x2, y2)


def circle(x, y, r, cls):
    return '<circle class="%s" cx="%g" cy="%g" r="%g"/>' % (cls, x, y, r)


def poly(points, cls):
    return '<polygon class="%s" points="%s"/>' % (cls, " ".join("%g,%g" % p for p in points))


def text(x, y, value, cls, anchor="middle"):
    return '<text class="%s" x="%g" y="%g" text-anchor="%s">%s</text>' % (cls, x, y, anchor, value)


def _leads(x1=36, x2=84):
    return line(16, 55, x1, 55) + line(x2, 55, 104, 55)


def _rays(n):
    """Up to four rays round a lamp: the brightness as a shape."""
    spots = ((60, 33, 60, 27), (77, 40, 82, 35), (43, 40, 38, 35), (60, 77, 60, 83))
    return "".join(line(*spots[i], cls="cp-ray") for i in range(min(n, 4)))


def _battery(part, level, flip):
    plus = 76 if flip else 44
    minus = 44 if flip else 76
    out = _leads(44, 76) + line(plus, 38, plus, 72, "cp-plate") + line(minus, 46, minus, 64, "cp-plate cp-thick")
    out += line(52, 46, 52, 64, "cp-plate cp-thick" if not flip else "cp-plate") + line(68, 38, 68, 72, "cp-plate" if not flip else "cp-plate cp-thick")
    return out + text(plus + (8 if flip else -8), 40, "+", "cp-mark") + text(minus - (8 if flip else -8), 40, "\u2212", "cp-mark")


def _lamp(part, level, flip):
    cls = "cp-bulb cp-l%d" % level
    out = _leads(42, 78) + circle(60, 55, 18, cls) + line(48, 43, 72, 67, "cp-thin") + line(72, 43, 48, 67, "cp-thin")
    if level == 5:
        return out + _rays(4) + poly([(60, 40), (71, 62), (49, 62)], "cp-danger") + text(60, 60, "!", "cp-bang")
    return out + _rays(level)


def _diode(part, level, flip, light=False):
    tip, tail = (48, 72) if flip else (72, 48)
    out = _leads(48, 72) + poly([(tail, 43), (tail, 67), (tip, 55)], "cp-arrow cp-l%d" % level) + line(tip, 43, tip, 67, "cp-plate")
    if light:
        out += line(58, 38, 66, 28, "cp-ray") + line(68, 42, 76, 32, "cp-ray")
        if level:
            out += _rays(level)
        if level == 5:
            out += text(60, 82, "!", "cp-bang")
    return out


def body(part, level=0, flip=None):
    """The symbol for one part. `level` is its brightness 0..5, when it has one."""
    flip = part.flip if flip is None else flip
    k = part.kind
    if k == "battery":
        return _battery(part, level, flip)
    if k == "resistor":
        zig = [(36, 55), (40, 45), (48, 65), (56, 45), (64, 65), (72, 45), (80, 65), (84, 55)]
        return _leads() + '<polyline class="cp-zig" points="%s"/>' % " ".join("%g,%g" % p for p in zig)
    if k == "lamp":
        return _lamp(part, level, flip)
    if k == "buzzer":
        out = _leads(42, 78) + poly([(42, 66), (45, 46), (60, 38), (75, 46), (78, 66)], "cp-bulb cp-l%d" % level) + circle(60, 70, 4, "cp-dot")
        return out + "".join(line(80 + 5 * i, 44 - 3 * i, 84 + 5 * i, 56, "cp-ray") for i in range(min(level, 3)))
    if k == "led":
        return _diode(part, level, flip, light=True)
    if k == "diode":
        return _diode(part, 0, flip)
    if k == "switch":
        arm = line(44, 55, 76, 55, "cp-arm") if part.closed else line(44, 55, 72, 37, "cp-arm")
        return _leads(44, 76) + arm + circle(44, 55, 4, "cp-dot") + circle(76, 55, 4, "cp-dot")
    if k == "button":
        y = 52 if part.closed else 40
        return (_leads(44, 76) + circle(44, 55, 4, "cp-dot") + circle(76, 55, 4, "cp-dot") + line(40, y, 80, y, "cp-arm")
                + line(60, y, 60, y - 12, "cp-arm") + line(50, y - 12, 70, y - 12, "cp-plate cp-thick"))
    if k == "capacitor":
        fill = min(abs(part.uv) / 9000000.0, 1.0)
        bar = '<rect class="cp-charge" x="54" y="%g" width="12" height="%g"/>' % (70 - 30 * fill, 30 * fill)
        return _leads(52, 68) + bar + line(52, 38, 52, 72, "cp-plate") + line(68, 38, 68, 72, "cp-plate")
    if k == "pot":
        frac = (10 - part.pos if flip else part.pos) / 10.0
        x = 36 + 48 * frac
        return (_leads(36, 84) + '<rect class="cp-track" x="36" y="47" width="48" height="16" rx="3"/>'
                + line(60, 88, 60, 76) + line(60, 76, x, 76) + line(x, 76, x, 65, "cp-arm") + poly([(x - 5, 71), (x + 5, 71), (x, 63)], "cp-arrow"))
    if k == "ground":
        return (line(60, 35, 60, 62) + line(44, 62, 76, 62, "cp-plate") + line(50, 70, 70, 70, "cp-plate") + line(56, 78, 64, 78, "cp-plate"))
    if k in ("voltmeter", "ammeter"):
        return _leads(42, 78) + circle(60, 55, 18, "cp-meter") + text(60, 62, "V" if k == "voltmeter" else "A", "cp-meterletter")
    return line(20, 55, 100, 55, "cp-wiredemo") + circle(20, 55, 5, "cp-dot") + circle(100, 55, 5, "cp-dot")


def icon(kind):
    """The symbol alone, for the drawer and the Parts Drawer cards."""
    from board import Part
    sample = Part(0, kind)
    return ('<svg class="cp-icon" viewBox="14 24 92 68" aria-hidden="true" focusable="false">%s</svg>' % body(sample, 2 if kind in ("lamp", "led") else 0))


def all_icons():
    return {k: icon(k) for k in parts.ORDER}
