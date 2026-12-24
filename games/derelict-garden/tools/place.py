"""Dev tool and test helper: find every layout of a section's fixtures and pots that brings every plant to full bloom.

    python3 games/derelict-garden/tools/place.py [section number ...]

A backtracking constraint solver. Pots are set down first (they decide the neighbour needs), then the solver takes the unmet need with the fewest
possible squares and branches on them, forbidding each square already tried so every layout is counted exactly once. When every need is met the
remaining fixtures are tried on every free square. Adding a fixture can only break two needs (a lamp lighting a shade plant, a pot crowding a plant
that wants space), so a branch that breaks one is dropped at once. Identical fixtures are not told apart."""

import sys
from itertools import combinations
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
if str(GAME_DIR) not in sys.path:
    sys.path.insert(0, str(GAME_DIR))

import plants  # noqa: E402
import rules  # noqa: E402

NEEDS_OF = {p["id"]: p["needs"] for p in plants.ALL}


class Full(Exception):
    pass


def _context(board):
    n = board["size"]
    floor = [c for c in range(n * n) if c not in board["hull"] and c not in board["beds"] and c not in board["plots"]]
    return {"floor": floor, "floor_set": set(floor)}


def solve(board, limit=13, needs_of=NEEDS_OF):
    """Every full-bloom layout (cell -> item), at most `limit` of them."""
    ctx = _context(board)
    found = []
    try:
        _pots(board, ctx, needs_of, {}, 0, found, limit)
    except Full:
        pass
    return found


def _pots(board, ctx, needs_of, placed, index, found, limit):
    if index < len(board["pots"]):
        pid = board["pots"][index]
        item = rules.pot_item(pid)
        floor_after = -1
        if index and board["pots"][index - 1] == pid:     # twin pots: keep their squares in order, so they are not counted twice
            floor_after = max(c for c, i in placed.items() if i == item)
        for cell in sorted(board["plots"]):
            if cell not in placed and cell > floor_after:
                placed[cell] = item
                _pots(board, ctx, needs_of, placed, index + 1, found, limit)
                del placed[cell]
        return
    growing = rules.plant_at(board, placed)
    for pid, cell in zip(board["plants"], rules.plant_cells(board, placed)):
        for need in needs_of[pid]:
            if need[0] in "NY" and not rules.needs_met(board, placed, (need,), cell, set(), growing)[0]:
                return
    left = dict(board["kit"])
    _fixtures(board, ctx, needs_of, placed, growing, left, set(), found, limit)


def _options(board, ctx, placed, left, banned, need, cell):
    kind = rules.NEED_FIXTURE[need]
    if not left.get(kind):
        return []
    n = board["size"]
    if need == "L":
        squares = rules.light_line(board, cell)
    elif need == "A":
        squares = rules.row_and_column(board, cell)
    else:
        squares = rules.neighbours(n, cell)
    return [(kind, x) for x in squares if x in ctx["floor_set"] and x not in placed and (kind, x) not in banned]


def _shade_cells(board, needs_of, placed):
    return [cell for pid, cell in zip(board["plants"], rules.plant_cells(board, placed)) if "D" in needs_of[pid]]


def _fixtures(board, ctx, needs_of, placed, growing, left, banned, found, limit):
    lit = rules.lit_cells(board, placed)
    cells = rules.plant_cells(board, placed)
    if any(cell in lit for cell in _shade_cells(board, needs_of, placed)):
        return
    best = None
    for pid, cell in zip(board["plants"], cells):
        needs = needs_of[pid]
        for need, ok in zip(needs, rules.needs_met(board, placed, needs, cell, lit, growing)):
            if ok or need[0] in "NY":
                continue
            options = _options(board, ctx, placed, left, banned, need, cell)
            if not options:
                return
            if best is None or len(options) < len(best):
                best = options
    if best is None:
        _rest(board, ctx, needs_of, placed, left, banned, found, limit)
        return
    tried = []
    for kind, square in best:
        placed[square] = kind
        left[kind] -= 1
        _fixtures(board, ctx, needs_of, placed, growing, left, banned, found, limit)
        left[kind] += 1
        del placed[square]
        banned.add((kind, square))
        tried.append((kind, square))
    banned.difference_update(tried)


def _rest(board, ctx, needs_of, placed, left, banned, found, limit):
    """Every need is met: put the leftover fixtures on every free square (all of them must be placed)."""
    kinds = [k for k, v in left.items() if v]
    shade = set(_shade_cells(board, needs_of, placed))

    def go(i, layout):
        if i == len(kinds):
            found.append(dict(layout))
            if len(found) >= limit:
                raise Full()
            return
        kind = kinds[i]
        free = [x for x in ctx["floor"] if x not in layout and (kind, x) not in banned]
        if kind == "lamp":
            free = [x for x in free if not shade.intersection(rules.light_line(board, x))]
        for chosen in combinations(free, left[kind]):
            for x in chosen:
                layout[x] = kind
            go(i + 1, layout)
            for x in chosen:
                del layout[x]

    go(0, dict(placed))


def main(argv):
    import sections
    for board in sections.ALL:
        if argv and str(board["number"]) not in argv:
            continue
        found = solve(board, limit=200)
        stored = board["answer"] in found
        print("section %2d %-18s %dx%d plants %2d layouts %3d stored layout %s" % (
            board["number"], board["name"], board["size"], board["size"], len(board["plants"]), len(found), "found" if stored else "MISSING"))


if __name__ == "__main__":
    main(sys.argv[1:])
