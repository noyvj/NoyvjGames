"""Material Match -- the drawings, as small SVG strings: a faceted swatch for each family (the shape names the family,
so colour is never the only cue) and a low-poly drawing of each kind of part for the workshop wall."""

import materials

_SHAPES = {
    "hexagon": ((20, 3), (35, 11.5), (35, 28.5), (20, 37), (5, 28.5), (5, 11.5)),
    "square": ((6, 6), (34, 6), (34, 34), (6, 34)),
    "triangle": ((20, 4), (37, 34), (3, 34)),
    "circle": ((20, 3), (29, 5), (35.5, 11), (37, 20), (35.5, 29), (29, 35), (20, 37), (11, 35), (4.5, 29), (3, 20), (4.5, 11), (11, 5)),
    "diamond": ((20, 2), (37, 20), (20, 38), (3, 20)),
    "pentagon": ((20, 3), (37, 16), (30.5, 36), (9.5, 36), (3, 16)),
}

# kind of part -> faces; each face is (shade 0 to 2, points) on a 40 by 40 field
_ART = {
    "hammer": ((0, "7,7 31,7 34,13 7,13"), (1, "7,13 34,13 31,18 10,18"), (2, "17,18 22,18 23,36 18,36")),
    "rod": ((0, "6,31 29,8 33,12 10,35"), (1, "29,8 33,5 36,8 33,12"), (2, "6,31 10,35 5,36")),
    "blade": ((0, "8,28 27,5 33,8 16,30"), (1, "16,30 33,8 30,17 20,31"), (2, "8,28 20,31 13,37 6,34")),
    "block": ((0, "8,14 20,8 33,14 21,20"), (1, "8,14 21,20 21,34 8,28"), (2, "21,20 33,14 33,28 21,34")),
    "drop": ((2, "19,3 21,3 21,14 19,14"), (0, "20,12 29,24 20,26 11,24"), (1, "11,24 20,26 20,37"), (2, "20,26 29,24 20,37")),
    "pane": ((2, "7,5 33,5 33,35 7,35"), (0, "10,8 30,8 10,30"), (1, "30,8 30,32 10,30")),
    "sheet": ((0, "4,16 16,8 16,30 4,38"), (1, "16,8 27,16 27,38 16,30"), (2, "27,16 37,8 37,30 27,38")),
    "wire": ((0, "5,10 9,7 35,13 31,16"), (1, "31,16 35,13 11,24 7,21"), (2, "7,21 11,24 35,31 31,34"), (0, "31,34 35,31 36,37 32,38")),
    "cloth": ((0, "10,5 16,8 24,8 30,5 37,13 30,18 20,16"), (1, "10,5 20,16 12,36 10,18 3,13"), (2, "20,16 30,18 28,36 12,36")),
    "pipe": ((0, "5,14 28,14 28,22 5,22"), (1, "5,22 28,22 28,28 5,28"), (2, "28,11 36,14 36,28 28,31")),
    "shoe": ((0, "9,7 21,7 22,23 9,23"), (1, "9,23 22,23 36,28 35,32 8,32"), (2, "8,32 35,32 35,36 8,36")),
    "wheel": ((0, "20,3 32,8 37,20 20,20"), (1, "37,20 32,32 20,37 20,20"), (2, "20,37 8,32 3,20 20,20"), (0, "3,20 8,8 20,3 20,20"),
              (2, "20,14 26,20 20,26 14,20")),
    "pot": ((0, "8,14 32,14 29,32 11,32"), (1, "11,32 29,32 26,36 14,36"), (2, "32,17 38,17 37,21 31,22"), (2, "14,9 26,9 30,14 10,14")),
    "lamp": ((0, "13,6 27,6 33,19 7,19"), (1, "18,19 22,19 22,31 18,31"), (2, "12,31 28,31 31,36 9,36")),
}
ART_KINDS = tuple(_ART)


def _points(pairs):
    return " ".join("%g,%g" % p for p in pairs)


def swatch(family):
    """A faceted gem of the family's shape: triangles fanned from a point off centre, in three shades."""
    corners = _SHAPES[materials.FAMILIES[family][1]]
    cx = sum(x for x, _y in corners) / len(corners) - 3
    cy = sum(y for _x, y in corners) / len(corners) - 3
    faces = "".join('<polygon class="mm-f%d" points="%s"/>' % (i % 3, _points((corners[i], corners[(i + 1) % len(corners)], (cx, cy))))
                    for i in range(len(corners)))
    return ('<svg class="mm-swatch mm-%s" viewBox="0 0 40 40" aria-hidden="true" focusable="false">%s</svg>' % (family, faces))


def part_art(kind, family):
    """The made part, coloured by the family of what it is made from ("" draws an empty outline)."""
    faces = "".join('<polygon class="mm-f%d" points="%s"/>' % (shade, points) for shade, points in _ART.get(kind, _ART["block"]))
    return '<svg class="mm-art mm-%s" viewBox="0 0 40 40" aria-hidden="true" focusable="false">%s</svg>' % (family or "empty", faces)
