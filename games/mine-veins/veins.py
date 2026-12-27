"""Vein Survey's solver. Pure Python, no DOM, no clock, no luck.

A vein is a straight run of ore squares, across or down. The list of vein lengths is given, veins never touch (not even at a corner), and each row and
column total says how many ore squares it holds. `solutions` tries every way of laying the veins, so a level with one result is proved to have one."""


def cells_of(r, c, length, down):
    return tuple((r + i, c) if down else (r, c + i) for i in range(length))


def halo(cells):
    return {(r + dr, c + dc) for r, c in cells for dr in (-1, 0, 1) for dc in (-1, 0, 1)}


def placements(size, length):
    out = []
    for r in range(size):
        for c in range(size):
            if c + length <= size:
                out.append(cells_of(r, c, length, False))
            if length > 1 and r + length <= size:
                out.append(cells_of(r, c, length, True))
    return out


def solutions(size, lengths, rows, cols, given=(), limit=2):
    """Every set of ore squares that fits (up to `limit`). `given` is [[r, c, 1 ore / 0 rock]]."""
    ore = {(r, c) for r, c, v in given if v}
    rock = {(r, c) for r, c, v in given if not v}
    order = sorted(lengths, reverse=True)
    options = {n: [p for p in placements(size, n) if not rock.intersection(p)] for n in set(order)}
    found, row_left, col_left = [], list(rows), list(cols)

    def place(i, start, used, blocked):
        if len(found) >= limit:
            return
        if i == len(order):
            if ore <= used and not any(row_left) and not any(col_left):
                if set(used) not in found:
                    found.append(set(used))
            return
        length = order[i]
        if any(cell in blocked and cell not in used for cell in ore):
            return
        first = start if i and order[i - 1] == length else 0
        for at in range(first, len(options[length])):
            cells = options[length][at]
            if blocked.intersection(cells):
                continue
            fits = True
            for r, c in cells:
                row_left[r] -= 1
                col_left[c] -= 1
                if row_left[r] < 0 or col_left[c] < 0:
                    fits = False
            if fits:
                place(i + 1, at + 1, used | set(cells), blocked | halo(cells))
            for r, c in cells:
                row_left[r] += 1
                col_left[c] += 1

    if sum(rows) == sum(cols) == sum(lengths):
        place(0, 0, frozenset(), frozenset())
    return found
