"""Derelict Garden -- the pure rules: what reaches what, which needs are met and how far a plant has grown. No DOM, no clock, no random.

A board is a dict made by sections.py: size n, "hull" (set of cell indexes), "beds" (cell -> plant id, fixed plants), "plots" (set of empty beds for pots),
"pots" (tuple of plant ids that arrive in pots), "plants" (tuple of plant ids, fixed beds first in reading order, then the pots; an index into it names
one "instance"), "kit" (fixture kind -> how many). A layout ("placed") is a dict cell -> item, where an item is a fixture kind or "pot:<plant id>"."""

FIXTURES = ("lamp", "pipe", "soil", "vent", "shade")
FIXTURE_NAMES = {"lamp": "Lamp", "pipe": "Pipe", "soil": "Soil bag", "vent": "Vent", "shade": "Shade panel"}
NEED_FIXTURE = {"L": "lamp", "W": "pipe", "S": "soil", "A": "vent", "D": "shade"}
LAMP_REACH = 2
STAGES = ("seed", "sprout", "leaf", "bloom")
BLOOM = 3
DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def row_col(n, cell):
    return divmod(cell, n)


def neighbours(n, cell):
    r, c = divmod(cell, n)
    return [(r + dr) * n + c + dc for dr, dc in DIRECTIONS if 0 <= r + dr < n and 0 <= c + dc < n]


def light_line(board, cell):
    """The squares within a lamp's reach of `cell` (the same set both ways): up to 2 steps straight, stopping at hull."""
    n = board["size"]
    r, c = divmod(cell, n)
    out = []
    for dr, dc in DIRECTIONS:
        for step in range(1, LAMP_REACH + 1):
            rr, cc = r + dr * step, c + dc * step
            if not (0 <= rr < n and 0 <= cc < n) or rr * n + cc in board["hull"]:
                break
            out.append(rr * n + cc)
    return out


def row_and_column(board, cell):
    n = board["size"]
    r, c = divmod(cell, n)
    return [x for x in [r * n + i for i in range(n)] + [i * n + c for i in range(n)] if x != cell]


def lit_cells(board, placed):
    lit = set()
    for cell, item in placed.items():
        if item == "lamp":
            lit.update(light_line(board, cell))
    return lit


def pot_item(pid):
    return "pot:" + pid


def plant_cells(board, placed):
    """Instance index -> the cell it stands on, or None for a pot not yet set down."""
    cells = sorted(board["beds"])
    at = list(cells)
    where = {item: cell for cell, item in placed.items() if item.startswith("pot:")}
    for pid in board["pots"]:
        at.append(where.get(pot_item(pid)))
    return at


def plant_at(board, placed):
    """cell -> plant id, for fixed beds and set-down pots."""
    out = dict(board["beds"])
    for cell, item in placed.items():
        if item.startswith("pot:"):
            out[cell] = item[4:]
    return out


def needs_met(board, placed, needs, cell, lit=None, growing=None):
    """One True/False per need of a plant standing on `cell` (all False while it is still in the tray)."""
    if cell is None:
        return [False] * len(needs)
    n = board["size"]
    lit = lit_cells(board, placed) if lit is None else lit
    growing = plant_at(board, placed) if growing is None else growing
    beside = neighbours(n, cell)
    near_items = {placed.get(x) for x in beside}
    near_plants = {growing.get(x) for x in beside}
    out = []
    for need in needs:
        if need == "L":
            out.append(cell in lit)
        elif need == "W":
            out.append("pipe" in near_items)
        elif need == "S":
            out.append("soil" in near_items)
        elif need == "A":
            out.append(any(placed.get(x) == "vent" for x in row_and_column(board, cell)))
        elif need == "D":
            out.append("shade" in near_items and cell not in lit)
        elif need.startswith("N:"):
            out.append(need[2:] in near_plants)
        else:
            out.append(need[2:] not in near_plants)
    return out


def stage_of(met):
    """Full bloom when every need is met; otherwise one step per need met."""
    if met and all(met):
        return BLOOM
    return min(sum(met), BLOOM - 1)


def judge(board, placed, needs_of):
    """For every instance: {"plant", "cell", "needs", "met", "stage"}. needs_of maps a plant id to its needs."""
    lit = lit_cells(board, placed)
    growing = plant_at(board, placed)
    out = []
    for pid, cell in zip(board["plants"], plant_cells(board, placed)):
        needs = needs_of[pid]
        met = needs_met(board, placed, needs, cell, lit, growing)
        out.append({"plant": pid, "cell": cell, "needs": needs, "met": met, "stage": stage_of(met)})
    return out


def is_full_bloom(judged):
    return all(row["stage"] == BLOOM for row in judged)


def accepts(board, cell, item):
    """Fixtures stand on open floor, pots on empty beds."""
    if not 0 <= cell < board["size"] ** 2:
        return False
    if item.startswith("pot:"):
        return cell in board["plots"]
    return cell not in board["hull"] and cell not in board["beds"] and cell not in board["plots"]


def stock(board):
    """item -> how many the section gives you."""
    out = dict(board["kit"])
    for pid in board["pots"]:
        out[pot_item(pid)] = out.get(pot_item(pid), 0) + 1
    return out


def left_in_tray(board, placed):
    out = stock(board)
    for item in placed.values():
        out[item] -= 1
    return out
