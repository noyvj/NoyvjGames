"""Binary Bakery -- the 48 bakes and the shop front as faceted low-poly SVG, built in code. A bake that has not been made is a dashed outline."""

from functools import lru_cache

TONES = {"pale": ("#e9c48c", "#f8e0b4"), "cream": ("#f0d9a8", "#fdf0cc"), "golden": ("#d8903f", "#f2bd6c"), "toast": ("#b36a2e", "#d99452"),
         "dark": ("#8a5230", "#b4784a"), "toffee": ("#c77a26", "#eba944"), "sea": ("#5c93a8", "#8fc0cf"), "berry": ("#b8607a", "#e391a6"),
         "mint": ("#6ea888", "#a2d3b4")}


def _p(points, fill, extra=""):
    return '<polygon fill="%s"%s points="%s"/>' % (fill, extra, " ".join("%g,%g" % p for p in points))


# Each shape is (body polygon, lit polygon) in a 40 by 30 box.
SHAPES = {
    "bun": ([(5, 25), (7, 15), (14, 9), (26, 9), (33, 15), (35, 25)], [(7, 15), (14, 9), (26, 9), (19, 17)]),
    "twin": ([(2, 25), (4, 15), (11, 11), (19, 15), (21, 15), (29, 11), (36, 15), (38, 25)], [(4, 15), (11, 11), (19, 15), (10, 18)]),
    "loaf": ([(4, 26), (4, 15), (9, 9), (31, 9), (36, 15), (36, 26)], [(4, 15), (9, 9), (31, 9), (29, 15)]),
    "roll": ([(3, 24), (6, 16), (14, 12), (26, 12), (34, 16), (37, 24), (30, 27), (10, 27)], [(6, 16), (14, 12), (26, 12), (20, 18)]),
    "braid": ([(3, 21), (9, 12), (15, 19), (20, 11), (26, 19), (31, 12), (37, 21), (31, 27), (25, 21), (20, 27), (14, 21), (9, 27)],
              [(9, 12), (15, 19), (20, 11), (26, 19), (31, 12), (26, 15), (20, 7), (14, 15)]),
    "ring": ([(4, 19), (10, 10), (20, 7), (30, 10), (36, 19), (30, 26), (20, 28), (10, 26)], [(10, 10), (20, 7), (30, 10), (20, 13)]),
    "pie": ([(3, 19), (10, 13), (30, 13), (37, 19), (32, 27), (8, 27)], [(3, 19), (10, 13), (30, 13), (37, 19), (28, 17), (12, 17)]),
    "tart": ([(5, 18), (12, 14), (28, 14), (35, 18), (31, 26), (9, 26)], [(10, 18), (15, 16), (25, 16), (30, 18), (25, 20), (15, 20)]),
    "cake": ([(6, 27), (6, 13), (12, 9), (28, 9), (34, 13), (34, 27)], [(6, 13), (12, 9), (28, 9), (34, 13), (28, 17), (12, 17)]),
    "slab": ([(6, 26), (6, 15), (13, 11), (34, 11), (34, 21), (27, 26)], [(6, 15), (13, 11), (34, 11), (27, 15)]),
    "crescent": ([(3, 25), (7, 14), (15, 9), (27, 9), (35, 15), (37, 25), (29, 19), (20, 17), (11, 19)], [(7, 14), (15, 9), (27, 9), (20, 14)]),
    "cookie": ([(9, 25), (5, 18), (10, 11), (20, 8), (30, 11), (35, 18), (31, 25), (20, 28)], [(10, 11), (20, 8), (30, 11), (20, 15)]),
    "muffin": ([(9, 16), (6, 14), (12, 7), (20, 5), (28, 7), (34, 14), (31, 16), (28, 28), (12, 28)], [(6, 14), (12, 7), (20, 5), (28, 7), (18, 12)]),
    "swirl": ([(6, 24), (6, 16), (12, 10), (24, 8), (32, 12), (35, 20), (30, 26), (12, 27)], [(12, 10), (24, 8), (32, 12), (22, 13)]),
    "pretzel": ([(3, 20), (8, 9), (18, 9), (20, 14), (22, 9), (32, 9), (37, 20), (30, 27), (20, 21), (10, 27)], [(8, 9), (18, 9), (20, 14), (12, 14)]),
}


def _topping(kind, shape):
    if kind == "plain":
        return ""
    if kind == "seeds":
        return "".join('<ellipse cx="%d" cy="%d" rx="1.2" ry="0.8" fill="#4a2a14"/>' % p for p in ((15, 14), (21, 12), (26, 15), (18, 18), (24, 20)))
    if kind == "sugar":
        return "".join('<rect x="%d" y="%d" width="1.6" height="1.6" fill="#fffdf6"/>' % p for p in ((14, 13), (20, 11), (25, 14), (17, 17), (23, 18), (28, 19)))
    if kind == "berries":
        return "".join('<circle cx="%d" cy="%d" r="2" fill="#6e2450"/>' % p for p in ((15, 14), (22, 12), (27, 16)))
    if kind == "choc":
        return "".join('<polygon fill="#3b2012" points="%d,%d %d,%d %d,%d"/>' % (x, y, x + 3, y - 1, x + 2, y + 2) for x, y in ((12, 17), (19, 13), (25, 18), (20, 21)))
    if kind == "icing":
        return '<path fill="none" stroke="#fff6ea" stroke-width="2" stroke-linejoin="round" d="M10 15 l5 3 l5 -4 l5 4 l5 -3"/>'
    if kind == "cross":
        return '<path fill="none" stroke="#7a431c" stroke-width="1.6" d="M14 12 l4 7 M20 11 l4 7 M26 12 l4 6"/>'
    if kind == "cheese":
        return "".join('<polygon fill="#ffd75e" points="%d,%d %d,%d %d,%d"/>' % (x, y, x + 5, y + 1, x + 2, y + 4) for x, y in ((10, 16), (19, 14), (26, 17)))
    if kind == "lattice":
        return '<path fill="none" stroke="#7a431c" stroke-width="1.4" d="M11 26 l12 -12 M19 27 l13 -13 M29 26 l-12 -12 M21 27 l-12 -12"/>'
    raise ValueError(kind)


def drawing(bake):
    """The inside of a 40 by 30 drawing of one bake."""
    body, lit = SHAPES[bake["shape"]]
    dark, light = TONES[bake["tone"]]
    parts = [_p(body, dark), _p(lit, light)]
    if bake["shape"] == "ring":
        parts.append(_p([(15, 17), (20, 15), (25, 17), (20, 20)], "#2a1a12"))
    parts.append(_topping(bake["topping"], bake["shape"]))
    return "".join(parts)


@lru_cache(maxsize=None)
def _bake_svg(shape, tone, topping, made):
    if not made:
        body = SHAPES[shape][0]
        inner = _p(body, "none", ' class="bk-ghost"')
    else:
        inner = drawing({"shape": shape, "tone": tone, "topping": topping})
    return '<svg class="bk-bake" viewBox="0 0 40 30" aria-hidden="true" focusable="false">%s</svg>' % inner


def bake_svg(bake, made):
    return _bake_svg(bake["shape"], bake["tone"], bake["topping"], made)


LAMPS = 8


def lamps_lit(count, total):
    return (count * LAMPS) // total if total else 0


def shop_svg(bakes, made_ids, label):
    """The shop front at night: a lamp row that lights with the share of the book filled, and a window of 48 places."""
    lit = lamps_lit(len(made_ids), len(bakes))
    parts = [_p([(0, 0), (400, 0), (400, 300), (0, 300)], "#120b12"), _p([(10, 44), (30, 14), (370, 14), (390, 44)], "#5a2f23"),
             _p([(20, 46), (380, 46), (380, 290), (20, 290)], "#4a2d1f"), _p([(32, 58), (368, 58), (368, 280), (32, 280)], "#1b1220")]
    for i in range(LAMPS):
        x = 45 + i * 44
        on = i < lit
        parts.append(_p([(x - 7, 32), (x, 24), (x + 7, 32), (x, 40)], "#ffd075" if on else "#3b2a26", ' class="bk-lamp%s"' % (" lit" if on else "")))
    for shelf in range(6):
        y = 94 + shelf * 36
        parts.append(_p([(36, y), (364, y), (364, y + 3), (36, y + 3)], "#6d4730"))
    for i, bake in enumerate(bakes):
        row, column = divmod(i, 8)
        x, y = 40 + column * 40, 63 + row * 36
        if bake["id"] in made_ids:
            parts.append('<g transform="translate(%d %d) scale(0.95)">%s</g>' % (x, y, drawing(bake)))
        else:
            parts.append('<g transform="translate(%d %d) scale(0.95)"><polygon fill="none" stroke="#5b4350" stroke-width="1" stroke-dasharray="2 2" points="%s"/></g>'
                         % (x, y, " ".join("%g,%g" % p for p in SHAPES[bake["shape"]][0])))
    return '<svg class="bk-shop" viewBox="0 0 400 300" role="img" aria-label="%s">%s</svg>' % (label, "".join(parts))
