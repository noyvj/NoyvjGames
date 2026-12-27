"""Scaffold Climb: where each piece reaches from the end of the scaffold, and every way up. No DOM.

A level's site is a list of rows (top first): "." open air, "#" wall, "o" a lantern to pass, "S" the foot of the scaffold, "G" the roof gap.
Pieces: L2 and L3 ladders go straight up, P2 and P3 planks go level (left or right), S is a short brace that goes up one and across one.
A plank cannot follow a plank: the run would sag."""

# id -> (rows up, columns across, the directions it may point)
PIECES = {
    "L2": (2, 0, ("up",)), "L3": (3, 0, ("up",)),
    "P2": (0, 2, ("left", "right")), "P3": (0, 3, ("left", "right")),
    "S": (1, 1, ("left", "right")),
}
NAMES = {"L2": "short ladder", "L3": "long ladder", "P2": "short plank", "P3": "long plank", "S": "brace"}


def find(site, mark):
    return [(r, c) for r, row in enumerate(site) for c, ch in enumerate(row) if ch == mark]


def cells_of(at, piece, direction):
    """The squares a piece covers when added at `at`, nearest first."""
    up, across, _ = PIECES[piece]
    sign = -1 if direction == "left" else 1
    r, c = at
    if piece == "S":
        return [(r - 1, c + sign)]
    if up:
        return [(r - i, c) for i in range(1, up + 1)]
    return [(r, c + sign * i) for i in range(1, across + 1)]


def walk(site, path):
    """Follow the pieces from the foot -> (every covered square in order, the end) or None if a piece does not fit."""
    at = find(site, "S")[0]
    covered, last = [at], None
    for piece, direction in path:
        step = place(site, covered, at, last, piece, direction)
        if step is None:
            return None
        covered += step
        at, last = step[-1], piece
    return covered, at


def place(site, covered, at, last, piece, direction):
    """The squares the next piece would cover, or None."""
    if piece not in PIECES or direction not in PIECES[piece][2]:
        return None
    if piece.startswith("P") and last and last.startswith("P"):
        return None
    cells = cells_of(at, piece, direction)
    for r, c in cells:
        if not (0 <= r < len(site) and 0 <= c < len(site[0])) or site[r][c] == "#" or (r, c) in covered:
            return None
    return cells


def counts_left(level, path):
    left = dict(level["stock"])
    for piece, _ in path:
        left[piece] = left.get(piece, 0) - 1
    return left


def next_moves(level, path):
    """Every piece that can be added now: [(piece, direction, squares)]."""
    walked = walk(level["site"], path)
    if walked is None:
        return []
    covered, at = walked
    left = counts_left(level, path)
    last = path[-1][0] if path else None
    out = []
    for piece, (_, _, directions) in PIECES.items():
        if left.get(piece, 0) < 1:
            continue
        for direction in directions:
            cells = place(level["site"], covered, at, last, piece, direction)
            if cells:
                out.append((piece, direction, cells))
    return out


def reached(site, path):
    """True when the scaffold ends on the roof gap having passed every lantern."""
    walked = walk(site, path)
    return bool(walked) and walked[1] == find(site, "G")[0] and set(find(site, "o")) <= set(walked[0])


def finishes(level, path, limit=50):
    """Up to `limit` complete paths that start with `path`."""
    out = []

    def climb(current):
        if reached(level["site"], current):
            out.append(list(current))
            return len(out) >= limit
        for piece, direction, _ in next_moves(level, current):
            current.append((piece, direction))
            stop = climb(current)
            current.pop()
            if stop:
                return True
        return False

    if walk(level["site"], path) is not None:
        climb(list(path))
    return out


def shortest(level, path=()):
    """The complete path with the fewest pieces that starts with `path`, or None."""
    found = finishes(level, list(path), limit=100000)
    return min(found, key=lambda p: (len(p), p)) if found else None
