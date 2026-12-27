"""Assembly Line -- every picture in the game, drawn as SVG text. Colours come from the page's style sheet (classes), so both themes work.
A paint is shown by its colour, its stripe pattern's class and a letter (R, B or Y), never by colour alone."""

import parts

_TURN = (270, 0, 90, 180)          # how far to turn a right-facing drawing for up, right, down, left


def _svg(cls, inner, box="0 0 48 48"):
    return '<svg class="%s" viewBox="%s" aria-hidden="true" focusable="false">%s</svg>' % (cls, box, inner)


def _rect(x, y, w, h, cls="body", r=2):
    return '<rect class="%s" x="%s" y="%s" width="%s" height="%s" rx="%s"/>' % (cls, x, y, w, h, r)


def _circle(x, y, r, cls="body"):
    return '<circle class="%s" cx="%s" cy="%s" r="%s"/>' % (cls, x, y, r)


def _path(d, cls="body"):
    return '<path class="%s" d="%s"/>' % (cls, d)


def _wheel(x, y, r):
    spokes = "M%s %sH%sM%s %sV%s" % (x - r, y, x + r, x, y - r, y + r)
    return _circle(x, y, r) + _path(spokes, "line") + _circle(x, y, max(2, r / 4), "pin")


# shape -> drawing on a 48 x 48 square
_SHAPE_ART = {
    "block": _rect(9, 14, 30, 24) + _path("M9 22q8 4 15 0t15 0M9 30q8 4 15 0t15 0", "line"),
    "sheet": _path("M8 15l30-4 3 22-30 5z") + _path("M14 19l8 14M24 17l8 14", "line"),
    "wire": _path("M6 30c8-18 12 14 18 0s10-18 18-2", "wire"),
    "cloth": _path("M8 12h32l-3 8 3 8-3 8H11l-3-8 3-8z") + _path("M12 20h24M12 28h24", "line"),
    "plank": _rect(5, 19, 38, 11) + _path("M10 24h12M28 26h10", "line"),
    "peg": _rect(18, 8, 12, 32, "body", 6) + _path("M18 16h12", "line"),
    "cup": _path("M13 14h22l-4 24H17z") + _path("M13 14h22", "rim"),
    "tube": _rect(8, 17, 32, 14, "body", 7) + '<ellipse class="rim" cx="36" cy="24" rx="4" ry="7"/>',
    "spring": _path("M12 38l24-5L12 28l24-5-24-5 24-5", "wire"),
    "sail": _path("M15 6l22 30H15z") + _path("M15 6v36", "mast"),
    "fin": _path("M12 38L30 9l6 29z") + _path("M22 34l8-14", "line"),
    "wheel": _wheel(24, 24, 16),
    "frame": _rect(8, 12, 32, 24) + _rect(15, 19, 18, 10, "hole"),
    "bell": _path("M14 33c2-22 8-24 10-24s8 2 10 24z") + _rect(11, 32, 26, 4) + _circle(24, 39, 3, "pin"),
    "whistle": _path("M6 19h30a8 8 0 0 1 0 16h-6l-4-6H6z") + _circle(33, 26, 3, "hole"),
    "ring": _circle(24, 24, 14, "loop"),
    "top": _path("M10 20h28L24 40z") + _rect(21, 8, 6, 12) + _path("M14 26h20", "line"),
    "boat": _path("M6 32h36l-7 9H13z") + _path("M23 7l13 21H23z", "second") + _path("M23 7v25", "mast"),
    "drum": _rect(11, 16, 26, 22) + '<ellipse class="second" cx="24" cy="16" rx="13" ry="5"/>' + _path("M12 20l8 16 8-16 8 16", "line"),
    "rattle": _circle(24, 17, 11) + _rect(21, 27, 6, 15, "second") + _circle(20, 15, 2, "pin") + _circle(28, 20, 2, "pin"),
    "jack": _path("M16 42l16-4-16-4 16-4-16-4", "wire") + _circle(24, 16, 9) + _circle(21, 14, 1.6, "pin") + _circle(27, 14, 1.6, "pin"),
    "rocket": _path("M24 5c9 8 9 22 6 30H18c-3-8-3-22 6-30z") + _path("M18 27l-8 12h8zM30 27l8 12h-8z", "second") + _circle(24, 19, 4, "hole"),
    "cart": _rect(8, 16, 32, 16) + _wheel(15, 35, 7) + _wheel(33, 35, 7),
    "kite": _path("M24 4l15 16-15 20L9 20z") + _path("M24 4v36M9 20h30", "line") + _path("M24 40q8 2 4 6", "wire"),
    "steamer": _path("M4 30h40l-6 11H11z") + _rect(14, 18, 14, 12, "second") + _rect(20, 8, 6, 10) + _wheel(35, 33, 9),
    "yacht": _rect(7, 29, 32, 6) + _path("M22 5l16 21H22z", "second") + _path("M22 5v24", "mast") + _wheel(13, 38, 6) + _wheel(34, 38, 6),
    "popup": _path("M12 26h24l-4 17H16z") + _path("M18 25l12-4-12-4", "wire") + _circle(24, 11, 7, "second") + _circle(21, 10, 1.4, "pin")
             + _circle(27, 10, 1.4, "pin"),
    "drummer": _rect(14, 26, 20, 15) + '<ellipse class="second" cx="24" cy="26" rx="10" ry="4"/>' + _circle(24, 10, 7, "second")
               + _path("M15 16l9 9M33 16l-9 9", "mast"),
    "comet": _path("M20 26c6-9 14-10 22-6-2 8-10 12-22 12z") + _path("M5 18l14 6M3 26h13M7 34l12-4", "wire") + _wheel(26, 35, 6) + _wheel(38, 31, 5),
    "chime": _rect(8, 8, 32, 7) + _path("M14 15v12M24 15v18M34 15v9", "mast") + _rect(11, 27, 6, 10, "second") + _rect(21, 33, 6, 11, "second")
             + _rect(31, 24, 6, 9, "second"),
}

_PAINT_LETTER = {"red": "R", "blue": "B", "yellow": "Y"}


def item(value, cls="item"):
    """A part or toy. Painted ones carry the paint's class and letter."""
    shape, paint = parts.shape_of(value), parts.paint_of(value)
    inner = _SHAPE_ART.get(shape, _circle(24, 24, 12))
    if paint:
        cls += " paint-" + paint
        inner += _circle(39, 39, 8, "badge") + '<text class="badge-letter" x="39" y="43" text-anchor="middle">%s</text>' % _PAINT_LETTER[paint]
    return _svg(cls, inner)


# ---- pieces ------------------------------------------------------------------------------------------------------------------
_GLYPH = {
    "saw": _circle(24, 24, 10, "tool") + _path("M24 10l3 5-6 0zM38 24l-5 3 0-6zM24 38l-3-5 6 0zM10 24l5-3 0 6z", "tool") + _circle(24, 24, 3, "pin"),
    "lathe": _circle(24, 24, 11, "tool") + _path("M24 13v22M17 16v16M31 16v16", "line"),
    "press": _rect(14, 10, 20, 7, "tool") + _path("M24 17v11M18 24l6 7 6-7", "toolline") + _rect(12, 34, 24, 5, "tool"),
    "roll": _circle(24, 15, 8, "tool") + _circle(24, 33, 8, "tool") + _circle(24, 15, 2, "pin") + _circle(24, 33, 2, "pin"),
    "drill": _rect(17, 9, 14, 12, "tool") + _path("M20 21h8l-4 18z", "tool") + _path("M21 26l6 2M22 32l4 2", "line"),
    "wind": _path("M24 24a3 3 0 1 1 3 3 7 7 0 1 1-7-7 11 11 0 1 1 11 11", "toolline"),
    "shear": _path("M13 13l20 20M35 13L15 33", "toolline") + _circle(14, 35, 4, "tool") + _circle(34, 35, 4, "tool"),
}


def _paint_glyph(colour):
    drop = _path("M24 9c8 11 11 15 11 20a11 11 0 0 1-22 0c0-5 3-9 11-20z", "drop paint-" + colour)
    return drop + '<text class="drop-letter" x="24" y="34" text-anchor="middle">%s</text>' % _PAINT_LETTER[colour]


def _glyph(op):
    return _paint_glyph(op) if op in parts.PAINTS else _GLYPH[op]


def _turned(d, inner):
    return '<g transform="rotate(%d 24 24)">%s</g>' % (_TURN[d], inner)


_BELT = _rect(0, 10, 48, 28, "belt", 0) + _path("M0 10h48M0 38h48", "rail")
_CHEVRONS = _path("M12 17l8 7-8 7M27 17l8 7-8 7", "chevron")
_ARROW = _path("M38 18l9 6-9 6z", "arrow")


def piece(tool_id, d=1, part=0):
    """One square of a piece facing `d`; `part` counts along a long piece from the square it starts on."""
    tool = parts.TOOLS[tool_id]
    ops = tool["ops"]
    if tool_id in ("belt", "long"):
        inner = _turned(d, _BELT + _CHEVRONS)
        if tool_id == "long":
            ends = ("M2 6v36" if part == 0 else "") + ("M46 6v36" if part == 2 else "")
            inner += _turned(d, _path("M0 6h48M0 42h48" + ends, "frame"))
    elif tool_id == "thrower":
        inner = _turned(d, _rect(4, 14, 20, 20, "plate") + _path("M14 30c6-22 20-22 26-6", "toolline") + _path("M34 22l8 8 2-12z", "arrow"))
    elif tool_id == "joiner":
        inner = _rect(5, 5, 38, 38, "plate") + _turned(d, _path("M10 10l14 14L10 38M24 24h14", "toolline") + _ARROW)
    elif len(ops) == 2:
        inner = (_rect(2, 2, 44, 44, "plate combo") + '<g transform="translate(0 6) scale(0.55)">%s</g>' % _glyph(ops[0])
                 + '<g transform="translate(21 16) scale(0.55)">%s</g>' % _glyph(ops[1]) + _turned(d, _ARROW))
    else:
        if part == 0:
            inner = _rect(3, 3, 42, 42, "plate") + _glyph(ops[0]) + _turned(d, _ARROW)
            if tool["span"] == 2:                                     # a bench machine is marked with two small squares
                inner += _rect(6, 6, 7, 7, "tool", 1) + _rect(15, 6, 7, 7, "tool", 1)
        else:
            inner = _turned(d, _rect(0, 3, 45, 42, "plate bench", 0) + _CHEVRONS + _ARROW)
    return _svg("piece", inner)


def feeder(d, raw):
    return _svg("piece feeder-art", _rect(2, 2, 44, 44, "hopper", 6) + '<g transform="translate(8 8) scale(0.66)">%s</g>' % _SHAPE_ART[raw]
                + _turned(d, _path("M39 16l9 8-9 8z", "arrow")))


def dock():
    return _svg("piece dock-art", _rect(4, 8, 40, 32, "crate") + _path("M4 8l40 32M44 8L4 40", "line") + _rect(4, 8, 40, 32, "outline"))


def pillar():
    return _svg("piece pillar-art", _rect(9, 4, 30, 40, "stone", 4) + _path("M9 15h30M9 29h30M24 4v11M17 15v14M31 29v15", "line"))


def design(floor, layout, cell_size=12):
    """A small plan of a design for the Design Book."""
    w, h = floor["w"], floor["h"]
    out = []
    for y in range(h):
        for x in range(w):
            out.append(_rect(x * cell_size, y * cell_size, cell_size - 1, cell_size - 1, "mini-floor", 1))

    def block(cell, cls, letter=""):
        x, y = cell % w * cell_size, cell // w * cell_size
        out.append(_rect(x, y, cell_size - 1, cell_size - 1, cls, 1))
        if letter:
            out.append('<text class="mini-letter" x="%s" y="%s" text-anchor="middle">%s</text>' % (x + cell_size / 2 - 0.5, y + cell_size - 3, letter))

    for c in floor["pillars"]:
        block(c, "mini-pillar", "#")
    for c, _d, _raw in floor["feeders"]:
        block(c, "mini-fixed", "F")
    block(floor["dock"], "mini-fixed", "D")
    letters = {"belt": "", "long": "L", "thrower": "T", "joiner": "J"}
    for anchor, (tool, d) in sorted(layout.items()):
        span = parts.TOOLS[tool]["span"]
        for k in range(span):
            cell = anchor + k * (-w, 1, w, -1)[d]
            x, y = cell % w * cell_size, cell // w * cell_size
            out.append(_rect(x, y, cell_size - 1, cell_size - 1, "mini-piece", 1))
            letter = letters.get(tool)
            if letter is None:
                letter = "M" if k == 0 else ""
            if letter == "":
                out.append('<g transform="translate(%s %s) scale(%s)">%s</g>' % (x, y, (cell_size - 1) / 48.0, _turned(d, _CHEVRONS)))
            else:
                out.append('<text class="mini-letter" x="%s" y="%s" text-anchor="middle">%s</text>'
                           % (x + cell_size / 2 - 0.5, y + cell_size - 3, letter))
    return _svg("mini", "".join(out), "0 0 %d %d" % (w * cell_size, h * cell_size))
