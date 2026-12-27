"""Frost Cloths: the sheets, where they can lie, and the fewest that cover every tender plant. No DOM, no luck.

A plot is rows of characters: "t" a tender plant (must be covered), "k" a hardy plant (likes the frost, stays bare), "x" a cane (would tear a sheet),
"." bare soil. A sheet is [kind, turn, row, column], anchored at its top-left square. Sheets may overlap."""

# kind: (name, rows, columns) with turn 0; turn 1 swaps rows and columns
SHEETS = {"pair": ("small sheet", 1, 2), "strip": ("long strip", 1, 3), "square": ("square cloth", 2, 2), "wide": ("wide cloth", 2, 3)}
ORDER = ("wide", "square", "strip", "pair")
BLOCKED = "kx"


def size(kind, turn):
    _, h, w = SHEETS[kind]
    return (w, h) if turn else (h, w)


def turns(kind):
    return (0,) if kind == "square" else (0, 1)


def cells(sheet):
    kind, turn, r, c = sheet
    h, w = size(kind, turn)
    return [(r + i, c + j) for i in range(h) for j in range(w)]


def lies(plot, sheet):
    """True when the sheet is inside the plot and over nothing it would harm."""
    return all(0 <= r < len(plot) and 0 <= c < len(plot[0]) and plot[r][c] not in BLOCKED for r, c in cells(sheet))


def tender(plot):
    return [(r, c) for r, row in enumerate(plot) for c, ch in enumerate(row) if ch == "t"]


def fewest(plot, stock, start=()):
    """A smallest list of sheets (added to `start`) that covers every tender plant within the stock, or None."""
    want = tender(plot)
    bit = {cell: 1 << i for i, cell in enumerate(want)}
    spots = {kind: [] for kind in stock}
    for kind in stock:
        for turn in turns(kind):
            for r in range(len(plot)):
                for c in range(len(plot[0])):
                    sheet = (kind, turn, r, c)
                    if lies(plot, sheet):
                        mask = sum(bit.get(cell, 0) for cell in cells(sheet))
                        if mask:
                            spots[kind].append((mask, sheet))
    covering = [[] for _ in want]
    for kind in ORDER:
        for mask, sheet in spots.get(kind, ()):
            for i in range(len(want)):
                if mask >> i & 1:
                    covering[i].append((mask, sheet, kind))
    for options in covering:
        options.sort(key=lambda o: -bin(o[0]).count("1"))
    left = dict(stock)
    covered = 0
    for sheet in start:
        left[sheet[0]] = left.get(sheet[0], 0) - 1
        covered |= sum(bit.get(cell, 0) for cell in cells(sheet))
    full = (1 << len(want)) - 1
    biggest = max((SHEETS[k][1] * SHEETS[k][2] for k in stock), default=1)
    seen = {}

    def search(done, room, used):
        if done == full:
            return []
        missing = bin(full & ~done).count("1")
        if room * biggest < missing:
            return None
        key = (done, used)
        if seen.get(key, -1) >= room:
            return None
        seen[key] = room
        lowest = next(i for i in range(len(want)) if not done >> i & 1)
        for mask, sheet, kind in covering[lowest]:
            if left.get(kind, 0) < 1:
                continue
            left[kind] -= 1
            rest = search(done | mask, room - 1, tuple(left[k] for k in sorted(left)))
            left[kind] += 1
            if rest is not None:
                return [sheet] + rest
        return None

    for count in range(0, sum(max(0, n) for n in left.values()) + 1):
        seen.clear()
        found = search(covered, count, tuple(left[k] for k in sorted(left)))
        if found is not None:
            return list(start) + found
    return None
