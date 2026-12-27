"""Salvage Yard -- all the art, drawn as SVG strings. Colours are CSS classes, so both themes work; nothing is told by colour alone
(pins are counted dots, bands are drawn lines or specks, an empty place is dashed and a fitted part is solid)."""


def outline(shape, x, y, w, h, cls):
    """One part's outline, centred on (x, y)."""
    left, top, right, bottom = x - w / 2, y - h / 2, x + w / 2, y + h / 2
    if shape == "circle":
        return '<ellipse class="%s" cx="%g" cy="%g" rx="%g" ry="%g"/>' % (cls, x, y, w / 2, h / 2)
    if shape == "square":
        return '<rect class="%s" x="%g" y="%g" width="%g" height="%g" rx="3"/>' % (cls, left, top, w, h)
    if shape == "capsule":
        return '<rect class="%s" x="%g" y="%g" width="%g" height="%g" rx="%g"/>' % (cls, left, top, w, h, min(w, h) / 2)
    if shape == "dome":
        return '<path class="%s" d="M%g %gC%g %g %g %g %g %gZ"/>' % (cls, left, bottom, left, top - h / 3, right, top - h / 3, right, bottom)
    if shape == "hexagon":
        points = ((left, y), (left + w / 4, top), (right - w / 4, top), (right, y), (right - w / 4, bottom), (left + w / 4, bottom))
    elif shape == "triangle":
        points = ((x, top), (right, bottom), (left, bottom))
    elif shape == "diamond":
        points = ((x, top), (right, y), (x, bottom), (left, y))
    else:                                                                                   # cross
        a, b = w / 6, h / 6
        points = ((x - a, top), (x + a, top), (x + a, y - b), (right, y - b), (right, y + b), (x + a, y + b), (x + a, bottom), (x - a, bottom),
                  (x - a, y + b), (left, y + b), (left, y - b), (x - a, y - b))
    return '<polygon class="%s" points="%s"/>' % (cls, " ".join("%g,%g" % p for p in points))


def markings(pins, band, x, y, w, h):
    """The band (lines or specks) and the pins (counted dots) on a part."""
    out = []
    reach = min(w, h) * 0.28
    if band == "striped":
        for k in (-1, 1):
            out.append('<line class="band" x1="%g" y1="%g" x2="%g" y2="%g"/>' % (x - reach, y + k * reach * 0.7, x + reach, y + k * reach * 0.7))
    elif band == "dotted":
        for dx in (-1, 0, 1):
            for dy in (-1, 1):
                out.append('<circle class="speck" cx="%g" cy="%g" r="%g"/>' % (x + dx * reach * 0.75, y + dy * reach * 0.75, max(0.7, reach / 7)))
    r = max(1.1, min(2.4, min(w, h) / 10))
    for i in range(pins):
        out.append('<circle class="pin" cx="%g" cy="%g" r="%g"/>' % (x + (i - (pins - 1) / 2) * r * 2.6, y, r))
    return "".join(out)


def icon(shape, pins, band, cls="icon"):
    """A pile part or a slot on its own (decorative: the words are printed beside it)."""
    size = {"capsule": (52, 24), "triangle": (44, 40), "dome": (50, 32)}.get(shape, (42, 42))
    return ('<svg class="%s" viewBox="0 0 60 52" aria-hidden="true" focusable="false">%s%s</svg>'
            % (cls, outline(shape, 30, 26, size[0], size[1], "body"), markings(pins, band, 30, 28 if shape in ("dome", "triangle") else 26, *size)))


def frame(job):
    """The viewBox around every part of this machine, so small machines are drawn as large as big ones."""
    left = min(p["x"] - p["w"] / 2 for p in job["parts"]) - 8
    right = max(p["x"] + p["w"] / 2 for p in job["parts"]) + 8
    top = min(p["y"] - p["h"] / 2 for p in job["parts"]) - 14
    bottom = max(p["y"] + p["h"] / 2 for p in job["parts"]) + 6
    width = max(right - left, 100)
    return "%g %g %g %g" % ((left + right - width) / 2, top, width, max(bottom - top, 70))


def drawing(job, fitted, outlines=True, label="", awake=False, newest=""):
    """The machine: fitted parts solid, empty slots dashed (hidden when `outlines` is off)."""
    out = []
    for p in sorted(job["parts"], key=lambda p: (p["layer"], p["id"])):
        box = (p["x"], p["y"], p["w"], p["h"])
        if p["id"] in fitted:
            cls = "part in" + (" newest" if p["id"] == newest else "") + (" light" if p["id"] in ("heart", "eye", "bulb", "valve", "tracker", "needle") else "")
            out.append('<g class="%s" data-part="%s">%s%s</g>' % (cls, p["id"], outline(p["shape"], *box, "body"), markings(p["pins"], p["band"], *box)))
        elif outlines:
            out.append('<g class="part slot" data-part="%s">%s</g>' % (p["id"], outline(p["shape"], *box, "body")))
    named = 'role="img" aria-label="%s"' % label if label else 'aria-hidden="true"'
    return '<svg class="machine%s" viewBox="%s" %s focusable="false">%s</svg>' % (" awake" if awake else "", frame(job), named, "".join(out))
