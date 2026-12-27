"""Fogwalk -- every picture, drawn as SVG by code. Flat facets only (a low-poly look); colours come from style.css classes and one hue per landmark.

A tile is 40 by 40: the top face is 34 high and a darker front face below gives the ground some depth."""

import landmarks

# ---- the landmarks, on the tile's 40 by 40 square; .a is the lit facet, .b the shaded one, .g a small glow, .s a stroke -------------
_FAMILY = {
    "stone": '<polygon class="a" points="14,30 16,11 22,8 22,30"/><polygon class="b" points="22,8 27,13 28,30 22,30"/>',
    "well": '<polygon class="a" points="11,22 20,19 20,31 11,28"/><polygon class="b" points="20,19 29,22 29,28 20,31"/>'
            '<path class="s" d="M13 22V11M27 22V11"/><polygon class="a" points="9,12 20,5 20,12"/><polygon class="b" points="20,5 31,12 20,12"/>',
    "sign": '<path class="s" d="M20 32V8"/><polygon class="a" points="12,9 28,9 32,12 28,15 12,15"/><polygon class="b" points="13,17 27,17 30,19 27,22 13,22"/>',
    "tower": '<polygon class="a" points="13,31 15,12 20,12 20,31"/><polygon class="b" points="20,12 25,12 27,31 20,31"/>'
             '<polygon class="a" points="11,13 20,2 20,13"/><polygon class="b" points="20,2 29,13 20,13"/><polygon class="g" points="18,17 22,17 22,22 18,22"/>',
    "hearth": '<polygon class="a" points="10,26 15,21 17,28"/><polygon class="b" points="17,28 25,28 21,32"/><polygon class="a" points="23,21 30,26 24,28"/>'
              '<polygon class="b" points="15,21 23,21 20,18"/><polygon class="g" points="18,26 20,20 23,26"/>',
    "cart": '<polygon class="a" points="9,19 28,14 31,23 13,27"/><polygon class="b" points="13,27 31,23 31,26 13,31"/>'
            '<circle class="s" cx="14" cy="29" r="4"/><path class="s" d="M14 25v8M10 29h8M28 15l7-6"/>',
    "tree": '<polygon class="b" points="17,32 19,20 23,20 24,32"/><polygon class="a" points="20,2 8,16 20,18"/><polygon class="b" points="20,2 32,16 20,18"/>'
            '<polygon class="a" points="8,16 11,25 20,18"/><polygon class="b" points="32,16 29,25 20,18"/><polygon class="a" points="11,25 29,25 20,18"/>',
    "bell": '<path class="s" d="M10 32V7h18v4"/><polygon class="a" points="22,12 28,12 28,24 20,24"/><polygon class="b" points="28,12 34,24 28,24"/>'
            '<circle class="g" cx="28" cy="27" r="2"/>',
    "boat": '<polygon class="a" points="6,20 34,20 29,29 13,29"/><polygon class="b" points="13,29 29,29 26,32 16,32"/><polygon class="b" points="10,20 30,20 26,16 15,16"/>',
    "door": '<polygon class="b" points="6,32 12,14 20,9 28,14 34,32"/><polygon class="a" points="15,32 15,20 20,16 25,20 25,32"/><circle class="g" cx="22" cy="26" r="1.4"/>',
    "statue": '<polygon class="b" points="13,33 15,28 26,28 28,33"/><polygon class="a" points="16,28 18,15 22,15 22,28"/><polygon class="b" points="22,15 25,28 22,28"/>'
              '<polygon class="a" points="17,9 21,6 24,10 21,14 18,13"/><path class="s" d="M24 12l5-3"/>',
    "ruin": '<polygon class="a" points="6,26 10,12 13,13 13,27"/><polygon class="b" points="16,32 16,23 19,23 19,33"/><polygon class="a" points="17,11 20,7 23,11 23,16 17,16"/>'
            '<polygon class="b" points="34,26 30,12 27,13 27,27"/><polygon class="a" points="24,23 28,31 24,33"/><polygon class="b" points="8,28 12,31 9,32"/>',
    "mushroom": '<polygon class="b" points="17,31 18,20 22,20 23,31"/><polygon class="a" points="7,22 13,12 20,10 20,22"/><polygon class="b" points="20,10 27,12 33,22 20,22"/>'
                '<polygon class="g" points="13,17 16,15 17,18"/><polygon class="g" points="24,18 27,16 28,20"/><polygon class="a" points="28,32 30,26 34,28 32,29 31,32"/>',
    "hive": '<polygon class="a" points="13,14 20,8 20,30 11,26"/><polygon class="b" points="20,8 27,14 29,26 20,30"/><path class="s" d="M12 19h16M11 24h18M20 4v4"/>'
            '<circle class="g" cx="20" cy="27" r="2"/>',
    "pole": '<path class="s" d="M20 33V9"/><polygon class="a" points="14,9 20,3 20,15"/><polygon class="b" points="20,3 26,9 20,15"/><polygon class="g" points="28,6 33,9 28,11"/>',
    "pool": '<polygon class="b" points="4,22 10,12 24,10 35,17 33,27 20,32 8,29"/><polygon class="a" points="9,22 13,15 24,14 30,19 28,25 19,28 12,26"/>'
            '<path class="g" d="M15 20h7l-2 2zM21 24h5l-2 1z"/>',
    "ring": '<polygon class="a" points="5,20 8,13 11,20"/><polygon class="b" points="14,12 17,6 20,12"/><polygon class="a" points="25,13 28,7 31,13"/>'
            '<polygon class="b" points="30,24 33,17 36,24"/><polygon class="a" points="23,32 26,25 29,32"/><polygon class="b" points="9,30 12,23 15,30"/>'
            '<polygon class="g" points="18,20 20,18 22,20 20,22"/>',
    "garden": '<polygon class="b" points="5,9 35,9 37,31 3,31"/><path class="s" d="M9 15h22M8 20h24M7 26h26"/><circle class="g" cx="12" cy="14" r="2"/>'
              '<circle class="a" cx="22" cy="19" r="2.4"/><circle class="g" cx="28" cy="25" r="2"/><circle class="a" cx="14" cy="25" r="2.4"/>',
    "shrine": '<polygon class="a" points="13,31 13,19 20,19 20,31"/><polygon class="b" points="20,19 27,19 27,31 20,31"/><polygon class="a" points="8,20 20,8 20,20"/>'
              '<polygon class="b" points="20,8 32,20 20,20"/><polygon class="g" points="17,31 17,25 23,25 23,31"/>',
    "cairn": '<polygon class="b" points="10,32 13,25 28,26 31,32"/><polygon class="a" points="13,26 17,19 26,20 27,26"/><polygon class="b" points="16,20 19,14 24,15 25,20"/>'
             '<polygon class="a" points="18,15 21,9 23,15"/>',
    "pillar": '<polygon class="a" points="11,33 12,9 19,9 19,33"/><polygon class="b" points="19,9 23,11 23,31 19,33"/><polygon class="a" points="10,9 14,4 23,6 23,10"/>'
              '<polygon class="g" points="28,8 30,12 34,13 30,14 28,18 27,14 23,13 27,12"/>',
    "flower": '<path class="s" d="M14 32v-10M25 32V17M32 32v-6"/><polygon class="a" points="14,14 19,21 14,24 9,21"/><polygon class="b" points="25,7 31,15 25,19 19,15"/>'
              '<polygon class="a" points="32,20 36,25 32,28 28,25"/><circle class="g" cx="14" cy="20" r="1.8"/><circle class="g" cx="25" cy="14" r="2"/>',
    "jar": '<polygon class="a" points="12,14 20,12 20,32 14,30"/><polygon class="b" points="20,12 28,14 26,30 20,32"/><polygon class="b" points="15,8 25,8 25,13 15,13"/>'
           '<polygon class="g" points="17,21 21,17 24,23 20,26"/>',
    "wheel": '<polygon class="a" points="6,20 11,11 20,8 29,11 34,20"/><polygon class="b" points="34,20 29,29 20,32 11,29 6,20"/>'
             '<path class="s" d="M20 8v24M6 20h28M11 11l18 18M29 11L11 29"/><polygon class="g" points="17,20 20,17 23,20 20,23"/>',
}


def shape(lid):
    """The landmark's drawing without a frame, wrapped in its hue."""
    row = landmarks.BY_ID[lid]
    body = _FAMILY[row["family"]]
    if landmarks.IDS.index(lid) % 2:
        body = '<g transform="matrix(-1 0 0 1 40 0)">%s</g>' % body
    return '<g class="mark-art" style="--h:%d">%s</g>' % (row["hue"], body)


def portrait(lid, seen=True):
    cls = "portrait" if seen else "portrait unfiled"
    return '<svg class="%s" viewBox="0 0 40 36" aria-hidden="true" focusable="false">%s</svg>' % (cls, shape(lid))


# ---- the ground -------------------------------------------------------------------------------------------------------------------
_LEAN = ((3, 4), (30, 6), (12, 27), (24, 22), (7, 16), (33, 29), (18, 9))


def _tuft(cell):
    x, y = _LEAN[cell % len(_LEAN)]
    return '<polygon class="tuft" points="%d,%d %d,%d %d,%d"/>' % (x, y + 4, x + 2, y, x + 4, y + 4)


def ground(letter, cell):
    out = '<polygon class="top-a t-%s" points="0,0 40,0 0,34"/><polygon class="top-b t-%s" points="40,0 40,34 0,34"/>' % (letter_name(letter), letter_name(letter))
    out += '<polygon class="front f-%s" points="0,34 40,34 40,40 0,40"/>' % letter_name(letter)
    if letter == ".":
        out += _tuft(cell)
    elif letter == ",":
        out += _tuft(cell) + _tuft(cell + 3) + '<circle class="bloom" cx="%d" cy="%d" r="1.6"/>' % _LEAN[(cell + 2) % len(_LEAN)]
    elif letter == "T":
        out += ('<polygon class="trunk" points="11,32 12,26 15,26 16,32"/><polygon class="leaf-a" points="13,4 4,27 13,27"/><polygon class="leaf-b" points="13,4 22,27 13,27"/>'
                '<polygon class="trunk" points="27,34 28,29 31,29 32,34"/><polygon class="leaf-a" points="29,10 21,30 29,30"/><polygon class="leaf-b" points="29,10 37,30 29,30"/>')
    elif letter == "^":
        out += ('<polygon class="rock-a" points="4,30 13,9 21,30"/><polygon class="rock-b" points="13,9 25,16 21,30"/>'
                '<polygon class="rock-a" points="20,31 29,14 29,31"/><polygon class="rock-b" points="29,14 37,31 29,31"/>')
    elif letter == "~":
        out += '<path class="ripple-line" d="M6 11l5-3 5 3M22 20l5-3 5 3M9 27l5-3 5 3"/>'
    elif letter == "G":
        out += ('<polygon class="post-a" points="6,34 6,10 11,8 11,34"/><polygon class="post-b" points="29,8 34,10 34,34 29,34"/>'
                '<polygon class="post-a" points="3,11 20,2 20,8 6,15"/><polygon class="post-b" points="20,2 37,11 34,15 20,8"/>'
                '<polygon class="flame" points="17,12 20,9 23,12 20,17"/>')
    return out


def letter_name(letter):
    return {".": "meadow", ",": "heath", "T": "woods", "^": "rock", "~": "water", "G": "gate"}[letter]


def fog(cell):
    x, y = _LEAN[cell % len(_LEAN)]
    return ('<polygon class="fog-a" points="0,0 40,0 0,40"/><polygon class="fog-b" points="40,0 40,40 0,40"/>'
            '<ellipse class="mist" cx="%d" cy="%d" rx="13" ry="5"/>' % (10 + x // 2, 8 + y))


GLIMMER = '<polygon class="glimmer" points="20,11 23,18 30,20 23,23 20,30 17,23 10,20 17,18"/>'


def lantern(kept):
    out = ('<circle class="halo" cx="20" cy="17" r="14"/><path class="s lamp-post" d="M20 34V23"/><polygon class="lamp-glass" points="14,14 20,11 20,25 15,22"/>'
           '<polygon class="lamp-glass2" points="20,11 26,14 25,22 20,25"/><polygon class="lamp-cap" points="12,14 20,7 28,14"/><polygon class="flame" points="18,19 20,15 22,19 20,21"/>')
    if kept:
        out += '<polygon class="keep-mark" points="30,2 38,2 38,13 34,10 30,13"/>'
    return out


def tile(letter, cell, state, mark=None, lantern_kind=None, glimmer=False, named=False):
    """One square. state: "lit", "memory" (mapped, now dark) or "fog". `mark` is a landmark id whose art shows on this square."""
    if state == "fog":
        body = fog(cell) + (GLIMMER if glimmer else "")
    else:
        body = ground("." if mark else letter, cell)
        if mark:
            body += shape(mark) if named else '<g class="unnamed">%s</g>' % shape(mark)
        if state == "memory":
            body += '<polygon class="veil" points="0,0 40,0 40,40 0,40"/>'
    if lantern_kind:
        body += lantern(lantern_kind == "kept")
    return '<svg class="tile" viewBox="0 0 40 40" aria-hidden="true" focusable="false">%s</svg>' % body


def thumb(valley, mapped, found):
    """The valley as a small map: only what has been charted is drawn."""
    n = valley["n"]
    where = {c: m["id"] for m in valley["marks"] for c in m["cells"]}
    out = []
    for i, letter in enumerate(valley["ground"]):
        x, y = i % n * 6, i // n * 6
        if not mapped >> i & 1:
            out.append('<rect class="th-fog" x="%d" y="%d" width="6" height="6"/>' % (x, y))
            continue
        out.append('<rect class="th-%s" x="%d" y="%d" width="6" height="6"/>' % (letter_name(letter), x, y))
        if i in where:
            found_cls = "th-found" if where[i] in found else "th-unfiled"
            out.append('<polygon class="%s" points="%d,%d %d,%d %d,%d %d,%d"/>' % (found_cls, x + 3, y, x + 6, y + 3, x + 3, y + 6, x, y + 3))
    return '<svg class="thumb" viewBox="0 0 %d %d" aria-hidden="true" focusable="false">%s</svg>' % (n * 6, n * 6, "".join(out))
