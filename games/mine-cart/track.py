"""Cart Line's track pieces and solver. Pure Python, no DOM, no clock, no luck.

A map is a list of rows: "F" a working face, "L" the lift, "#" rock, "." floor where track can lie. A piece's ends are a set of sides (N 1, E 2, S 4,
W 8). `fewest` works out the shortest network of straights, curves and switches joining every face to the lift (a Steiner tree with three-way joins
at most), so its count is proved to be the smallest."""

N, E, S, W = 1, 2, 4, 8
SIDES = ((N, -1, 0, S), (E, 0, 1, W), (S, 1, 0, N), (W, 0, -1, E))
SHAPES = {"straight": (E | W, N | S), "curve": (N | E, E | S, S | W, W | N), "switch": (E | S | W, N | S | W, N | E | W, N | E | S)}


def mask(piece):
    return SHAPES[piece[0]][piece[1]]


def find(level_map, letter):
    return [(r, c) for r, row in enumerate(level_map) for c, ch in enumerate(row) if ch == letter]


def neighbours(level_map, cell):
    for side, dr, dc, back in SIDES:
        r, c = cell[0] + dr, cell[1] + dc
        if 0 <= r < len(level_map) and 0 <= c < len(level_map[0]):
            yield side, (r, c), back


def analyse(level_map, pieces):
    """(loose ends as [(cell, side)], {terminal: tracks joined to it}, the terminals and cells the lift can reach). `pieces` is {cell: ends}."""
    terminals = set(find(level_map, "F")) | set(find(level_map, "L"))
    loose, joins, links = [], {t: 0 for t in terminals}, {}
    for cell, ends in pieces.items():
        for side, other, back in neighbours(level_map, cell):
            if not ends & side:
                continue
            if other in terminals:
                joins[other] += 1
            elif not pieces.get(other, 0) & back:
                loose.append((cell, side))
                continue
            links.setdefault(cell, set()).add(other)
            links.setdefault(other, set()).add(cell)
        for side, dr, dc, _ in SIDES:
            if ends & side and not (0 <= cell[0] + dr < len(level_map) and 0 <= cell[1] + dc < len(level_map[0])):
                loose.append((cell, side))
    reached, stack = set(), list(find(level_map, "L"))
    while stack:
        here = stack.pop()
        if here not in reached:
            reached.add(here)
            stack.extend(links.get(here, ()))
    return loose, joins, reached


def fewest(level_map):
    """(number of pieces, {cell: (kind, turn)}) for a shortest network, or None."""
    faces, lift = find(level_map, "F"), find(level_map, "L")[0]
    floor = find(level_map, ".")
    everyone = (1 << len(faces)) - 1
    best = {}                                                   # (cell, faces below it) -> (pieces, what feeds it)

    def feeds(v, mask_):
        out = []
        for _, w, _ in neighbours(level_map, v):
            if (w, mask_) in best:
                out.append((best[(w, mask_)][0], w, mask_))
            elif w in faces and mask_ == 1 << faces.index(w):
                out.append((0, w, 0))
        return out

    changed = True
    while changed:
        changed = False
        for below in range(1, everyone + 1):
            for v in floor:
                options = [(1 + cost, ((w, m),)) for cost, w, m in feeds(v, below)]
                part = (below - 1) & below
                while part:
                    for a, wa, ma in feeds(v, part):
                        options += [(1 + a + b, ((wa, ma), (wb, mb))) for b, wb, mb in feeds(v, below ^ part) if wa != wb]
                    part = (part - 1) & below
                if options:
                    cost, fed = min(options)
                    if (v, below) not in best or cost < best[(v, below)][0]:
                        best[(v, below)] = (cost, fed)
                        changed = True
    ends = [(best[(v, everyone)][0], v) for _, v, _ in neighbours(level_map, lift) if (v, everyone) in best]
    if not ends:
        return None
    count, root = min(ends)
    used = {}

    def side_to(a, b):
        return next(side for side, other, _ in neighbours(level_map, a) if other == b)

    def walk(v, below, parent):
        if v in used:
            return False
        used[v] = side_to(v, parent)
        for w, m in best[(v, below)][1]:
            used[v] |= side_to(v, w)
            if m and not walk(w, m, v):
                return False
        return True

    if not walk(root, everyone, lift) or len(used) != count:
        return None
    pieces = {}
    for cell, ends_ in used.items():
        kind, turn = next((k, t) for k, shapes in SHAPES.items() for t, shape in enumerate(shapes) if shape == ends_)
        pieces[cell] = (kind, turn)
    return count, pieces
