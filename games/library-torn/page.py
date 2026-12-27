"""The torn page with no DOM: what each scrap shows, which tears meet, and a solver that finds every way the scraps fit the frame.

A level's "text" is rows * 2 lines of equal width; "vtears" (rows x cols-1) and "htears" (rows-1 x cols) name the tear on each join, and
"home" gives the frame spot (row by row) that each scrap was torn from. 0 is a clean page edge."""

import re

LINES = 2                                   # lines of text on one scrap
TEARS = ("straight", "wave", "point", "notch", "step", "saw")
SIDES = ("top", "right", "bottom", "left")


def width_of(level):
    return len(level["text"][0]) // level["cols"]


def fragment(level, spot):
    """The two text fragments of the scrap torn from a spot."""
    r, c = divmod(spot, level["cols"])
    w = width_of(level)
    return [level["text"][r * LINES + i][c * w:(c + 1) * w] for i in range(LINES)]


def edges(level, spot):
    """(top, right, bottom, left) tear numbers of the scrap torn from a spot."""
    rows, cols = level["rows"], level["cols"]
    r, c = divmod(spot, cols)
    return (level["htears"][r - 1][c] if r else 0, level["vtears"][r][c] if c < cols - 1 else 0,
            level["htears"][r][c] if r < rows - 1 else 0, level["vtears"][r][c - 1] if c else 0)


def piece(level, i):
    spot = level["home"][i]
    return {"text": fragment(level, spot), "edges": list(edges(level, spot))}


def pieces(level):
    return [piece(level, i) for i in range(len(level["home"]))]


def answer(level):
    spots = [None] * len(level["home"])
    for i, spot in enumerate(level["home"]):
        spots[spot] = i
    return spots


def bad_joins(level, spots):
    """Pairs of neighbouring filled spots whose tears do not meet, plus filled spots with a torn edge on the frame."""
    rows, cols = level["rows"], level["cols"]
    shapes = pieces(level)
    out = []
    for spot, i in enumerate(spots):
        if i is None:
            continue
        r, c = divmod(spot, cols)
        top, right, bottom, left = shapes[i]["edges"]
        for side, mine, on_frame, other, theirs in ((0, top, r == 0, spot - cols, 2), (1, right, c == cols - 1, spot + 1, 3),
                                                    (2, bottom, r == rows - 1, spot + cols, 0), (3, left, c == 0, spot - 1, 1)):
            if on_frame:
                if mine:
                    out.append((spot, side))
            elif not mine:
                out.append((spot, side))
            elif spots[other] is not None and shapes[spots[other]]["edges"][theirs] != mine:
                out.append((spot, side))
    return out


def lines_of(level, spots):
    """The page as it reads now; an empty spot reads as dots."""
    cols, w = level["cols"], width_of(level)
    shapes = pieces(level)
    out = []
    for r in range(level["rows"]):
        for i in range(LINES):
            out.append("".join(shapes[spots[r * cols + c]]["text"][i] if spots[r * cols + c] is not None else "." * w for c in range(cols)))
    return out


def fits(level, limit=20000):
    """Every full arrangement whose tears all meet and whose frame edges are clean."""
    rows, cols = level["rows"], level["cols"]
    shapes = [p["edges"] for p in pieces(level)]
    out, spots, used = [], [], set()

    def place(spot):
        if len(out) >= limit:
            return
        if spot == rows * cols:
            out.append(list(spots))
            return
        r, c = divmod(spot, cols)
        need_top = shapes[spots[spot - cols]][2] if r else 0
        need_left = shapes[spots[spot - 1]][1] if c else 0
        for i, (top, right, bottom, left) in enumerate(shapes):
            if i in used or top != need_top or left != need_left or (right == 0) != (c == cols - 1) or (bottom == 0) != (r == rows - 1):
                continue
            used.add(i)
            spots.append(i)
            place(spot + 1)
            spots.pop()
            used.remove(i)

    place(0)
    return out


def words(lines):
    return [w for w in re.split(r"[^a-z']+", " ".join(lines).lower()) if w]


def readings(level, vocabulary):
    """The fitting arrangements that read as real words all through."""
    return [spots for spots in fits(level) if all(w in vocabulary for w in words(lines_of(level, spots)))]


def describe(level, i):
    """One scrap in words, for screen readers."""
    shape = piece(level, i)
    text = " / ".join("“%s”" % t.strip() for t in shape["text"])
    torn = ", ".join("%s %s" % (side, TEARS[e]) for side, e in zip(SIDES, shape["edges"]))
    return "%s; edges: %s" % (text, torn)
