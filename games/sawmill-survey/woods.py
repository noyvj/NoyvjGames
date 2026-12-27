"""Forest Survey's woods and the logic solver. Pure Python, no DOM, no clock, no luck.

A wood is a list of rows: "T" a tree, "." clear ground, "~" a pond (not surveyed). A clear square's number is how many trees stand in the eight
squares around it. The solver only ever says what the numbers prove, so a wood it can finish never needs a guess."""


def land(wood):
    return [(r, c) for r, row in enumerate(wood) for c, ch in enumerate(row) if ch != "~"]


def trees(wood):
    return {(r, c) for r, c in land(wood) if wood[r][c] == "T"}


def around(wood, cell):
    r, c = cell
    out = []
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            rr, cc = r + dr, c + dc
            if (dr or dc) and 0 <= rr < len(wood) and 0 <= cc < len(wood[0]) and wood[rr][cc] != "~":
                out.append((rr, cc))
    return out


def number(wood, cell):
    return sum(1 for r, c in around(wood, cell) if wood[r][c] == "T")


def flood(wood, cell, opened):
    """Walk onto a clear square; a square with no trees around it walks on to its neighbours too."""
    out = set(opened)
    stack = [tuple(cell)]
    while stack:
        here = stack.pop()
        if here in out:
            continue
        out.add(here)
        if number(wood, here) == 0:
            stack.extend(around(wood, here))
    return out


def clues(wood, opened, known):
    """[(unknown squares, trees among them, the square whose number says so or None for the whole wood's count)]."""
    out = []
    for cell in sorted(opened):
        unknown = frozenset(n for n in around(wood, cell) if n not in opened and n not in known)
        if unknown:
            out.append((unknown, number(wood, cell) - sum(1 for n in around(wood, cell) if n in known), cell))
    rest = frozenset(n for n in land(wood) if n not in opened and n not in known)
    if rest:
        out.append((rest, len(trees(wood)) - len(known), None))
    return out


def step(wood, opened, known, simple=False):
    """One round of deduction: ({clear square: source}, {tree square: source}). `simple` uses one number at a time."""
    facts = clues(wood, opened, known)
    clear, standing = {}, {}

    def note(squares, count, source):
        if count == 0:
            for s in squares:
                clear.setdefault(s, source)
        elif count == len(squares):
            for s in squares:
                standing.setdefault(s, source)

    for squares, count, source in facts:
        if simple and source is None:
            continue
        note(squares, count, source)
    if not simple and not clear and not standing:
        for small, a, source in facts:
            for big, b, other in facts:
                if small < big:
                    note(big - small, b - a, other if other is not None else source)
    return clear, standing


def solve(wood, opened, simple=False):
    """(squares opened by logic alone, trees proved on the way)."""
    opened, known = set(opened), set()
    while True:
        clear, standing = step(wood, opened, known, simple)
        if not clear and not standing:
            return opened, known
        known |= set(standing)
        for cell in clear:
            opened = flood(wood, cell, opened)


def next_clear(wood, opened):
    """({clear square: source} provable next, {tree: source} proved on the way there)."""
    known, proved = set(), {}
    while True:
        clear, standing = step(wood, opened, known)
        if clear or not standing:
            return clear, proved or standing
        proved.update(standing)
        known |= set(standing)


def clearable(wood, start):
    begin = flood(wood, start, set())
    return set(solve(wood, begin)[0]) == set(land(wood)) - trees(wood)
