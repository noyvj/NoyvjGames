"""Sonar Archive -- contact outlines (free polyominoes) and every way each one can lie on a chart. Cells are bit numbers: y * n + x."""

SHAPES = {
    "two": "XX", "three": "XXX", "bend": "X./XX",
    "block": "XX/XX", "tee": "XXX/.X.", "bar4": "XXXX", "skew": ".XX/XX.", "ell": "X./X./XX",
    "f5": ".XX/XX./.X.", "i5": "XXXXX", "l5": "X./X./X./XX", "n5": ".X/.X/XX/X.", "p5": "XX/XX/X.", "t5": "XXX/.X./.X.",
    "u5": "X.X/XXX", "v5": "X../X../XXX", "w5": "X../XX./.XX", "x5": ".X./XXX/.X.", "y5": ".X/XX/.X/.X", "z5": "XX./.X./.XX",
    "rect6": "XXX/XXX", "stairs6": "X../XX./XXX", "c6": "XXX/X../XX.", "t6": "XXXX/.X../.X..", "cross6": ".X./XXX/.X./.X.",
    "dumb6": "XX.../.XXXX", "s6": "XXX../..XXX", "h6": "X.X/XXX/X..", "v6": "XXXX/X.../X...", "p6": "XXXX/XX..", "y6": "X.X./XXXX",
    "u6": "X..X/XXXX", "z6": "XX./.X./.X./.XX", "fish6": ".XX./XXXX", "long6": "X..../XXXXX", "w6": "XX./.XX/..XX",
}


def cells(name):
    return tuple((x, y) for y, row in enumerate(SHAPES[name].split("/")) for x, mark in enumerate(row) if mark == "X")


def _norm(points):
    mx = min(x for x, _y in points)
    my = min(y for _x, y in points)
    return tuple(sorted((x - mx, y - my) for x, y in points))


def orientations(name):
    """Every distinct turn and mirror image of a shape, in a fixed order."""
    out = []
    points = cells(name)
    for _flip in range(2):
        for _turn in range(4):
            points = [(-y, x) for x, y in points]
            norm = _norm(points)
            if norm not in out:
                out.append(norm)
        points = [(-x, y) for x, y in points]
    return out


def size(name):
    return len(cells(name))


def grow(mask, n):
    """The mask plus every square touching it, corners included."""
    full = (1 << (n * n)) - 1
    left = 0
    for y in range(n):
        left |= 1 << (y * n)
    right = left << (n - 1)
    wide = mask | ((mask & ~right) << 1) | ((mask & ~left) >> 1)
    return (wide | (wide << n) | (wide >> n)) & full


_cache = {}


def placements(name, n):
    """[(mask, mask plus its border)] for every place on an n x n chart."""
    key = (name, n)
    if key not in _cache:
        out = []
        for shape in orientations(name):
            w = max(x for x, _y in shape) + 1
            h = max(y for _x, y in shape) + 1
            for oy in range(n - h + 1):
                for ox in range(n - w + 1):
                    mask = 0
                    for x, y in shape:
                        mask |= 1 << ((oy + y) * n + ox + x)
                    out.append((mask, grow(mask, n)))
        _cache[key] = out
    return _cache[key]
