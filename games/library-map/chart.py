"""The broken map with no DOM. A fragment is a square: its corners are land (0) or water (1), top-left clockwise, and on each side a road may
leave at one of three points (0 is none). Two fragments join when the side they share shows the same ground at both ends and the same road.
A level's "tiles" are its fragments, "home" the space each belongs in, and "frame" the pencil marks on the old frame: [space, side, ground, ground, road]."""

SIDES = ("top", "right", "bottom", "left")
# The two corners at the ends of each side, read left to right or top to bottom.
ENDS = ((0, 1), (1, 2), (3, 2), (0, 3))
FACING = (2, 3, 0, 1)


def edge(tile, side):
    a, b = ENDS[side]
    return (tile["corners"][a], tile["corners"][b], tile["roads"][side])


def neighbours(level, spot):
    """(side, space beyond it or None for the frame) for each side of a space."""
    rows, cols = level["rows"], level["cols"]
    r, c = divmod(spot, cols)
    return ((0, spot - cols if r else None), (1, spot + 1 if c < cols - 1 else None),
            (2, spot + cols if r < rows - 1 else None), (3, spot - 1 if c else None))


def marks_of(level):
    return {(spot, side): (a, b, road) for spot, side, a, b, road in level["frame"]}


def bad_joins(level, spots):
    """(space, side) wherever a placed fragment does not meet its neighbour or the frame's pencil mark."""
    tiles, frame, out = level["tiles"], marks_of(level), []
    for spot, i in enumerate(spots):
        if i is None:
            continue
        for side, other in neighbours(level, spot):
            mine = edge(tiles[i], side)
            if other is None:
                if (spot, side) in frame and frame[(spot, side)] != mine:
                    out.append((spot, side))
            elif spots[other] is not None and edge(tiles[spots[other]], FACING[side]) != mine:
                out.append((spot, side))
    return out


def answer(level):
    spots = [None] * len(level["home"])
    for i, spot in enumerate(level["home"]):
        spots[spot] = i
    return spots


def solutions(level, limit=2):
    """Every full map that meets on every join and every pencil mark, at most `limit` of them."""
    tiles, frame, cols = level["tiles"], marks_of(level), level["cols"]
    total = level["rows"] * cols
    sides = [[edge(t, s) for s in range(4)] for t in tiles]
    around = [neighbours(level, spot) for spot in range(total)]
    out, spots, used = [], [], set()

    def place(spot):
        if len(out) >= limit:
            return
        if spot == total:
            out.append(list(spots))
            return
        need = []
        for side, other in around[spot]:
            if other is None:
                if (spot, side) in frame:
                    need.append((side, frame[(spot, side)]))
            elif other < spot:
                need.append((side, sides[spots[other]][FACING[side]]))
        for i, shape in enumerate(sides):
            if i not in used and all(shape[side] == want for side, want in need):
                used.add(i)
                spots.append(i)
                place(spot + 1)
                spots.pop()
                used.remove(i)

    place(0)
    return out


def side_words(tile, side):
    a, b, road = edge(tile, side)
    ground = ("land", "water")
    text = ground[a] if a == b else "%s then %s" % (ground[a], ground[b])
    if road:
        text += " with a road %s" % (("near the start", "in the middle", "near the end")[road - 1])
    return "%s %s" % (SIDES[side], text)


def describe(tile):
    """One fragment in words, for screen readers."""
    mark = ", shows a %s" % tile["mark"] if tile["mark"] else ""
    return ", ".join(side_words(tile, s) for s in range(4)) + mark
