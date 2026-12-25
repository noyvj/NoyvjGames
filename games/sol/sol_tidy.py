"""R4-PS-29: tidy base. Lay your buildings out on a 6x6 plot for each world; neighbours of the same kind look neat
and add up to 5% to that world's production. Entirely optional, and nothing is ever wrong."""

from sol_ft import add_hook, field, refuse, state, view, world_open
from sol_rules import PLANET_DISPLAY_NAMES, PLANETS, planet_state

SIDE = 6
EMPTY, MINER, RECYCLER = ".", "m", "r"
BONUS = 0.05
MIN_PIECES = 4


def _clean(value):
    if not isinstance(value, dict):
        return None
    return {world: grid for world, grid in value.items()
            if world in PLANETS and isinstance(grid, str) and len(grid) == SIDE * SIDE and set(grid) <= set(".mr")}


field("bases", dict, _clean, keep=False)


def owned(world):
    return {MINER: planet_state[world]["generator_count"], RECYCLER: planet_state[world]["recycler_count"]}


def grid_of(world):
    """The plot, leaving out any pieces you no longer own."""
    left = owned(world)
    cells = list(state["bases"].get(world, EMPTY * SIDE * SIDE))
    for i, kind in enumerate(cells):
        if kind != EMPTY:
            if left[kind] > 0:
                left[kind] -= 1
            else:
                cells[i] = EMPTY
    return "".join(cells)


def neighbours(i):
    row, col = divmod(i, SIDE)
    for r, c in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)):
        if 0 <= r < SIDE and 0 <= c < SIDE:
            yield r * SIDE + c


def neatness(grid):
    """(pieces with a like neighbour, pieces)."""
    pieces = [i for i, kind in enumerate(grid) if kind != EMPTY]
    return sum(1 for i in pieces if any(grid[j] == grid[i] for j in neighbours(i))), len(pieces)


def bonus(world):
    if world not in state["bases"]:
        return 0.0
    neat, pieces = neatness(grid_of(world))
    return BONUS * neat / pieces if pieces >= MIN_PIECES else 0.0


add_hook("yield", "Tidy base", lambda world: 1 + bonus(world))


def _tap(text):
    """"World:cell": empty, then miner, then Recycler, then empty again, within what you own."""
    world, _, cell = text.partition(":")
    if world not in PLANETS or not world_open(world) or not cell.isdigit() or int(cell) >= SIDE * SIDE:
        return refuse("That plot is not open.")
    cells = list(grid_of(world))
    i = int(cell)
    have = owned(world)
    order = [EMPTY, MINER, RECYCLER]
    start = order.index(cells[i])
    for step in (1, 2, 3):
        kind = order[(start + step) % 3]
        if kind == EMPTY or cells.count(kind) - (cells[i] == kind) < have[kind]:
            cells[i] = kind
            break
    state["bases"] = dict(state["bases"], **{world: "".join(cells)})
    return ""


def _clear(world):
    state["bases"] = {w: g for w, g in state["bases"].items() if w != world}
    return ""


def _tidy_data():
    worlds = []
    for world in PLANETS:
        if not world_open(world):
            continue
        grid = grid_of(world)
        neat, pieces = neatness(grid)
        have = owned(world)
        worlds.append({"key": world, "name": PLANET_DISPLAY_NAMES.get(world, world), "grid": grid, "neat": neat,
                       "pieces": pieces, "bonus": round(bonus(world) * 100, 1),
                       "spareMiners": int(have[MINER]) - grid.count(MINER), "spareRecyclers": int(have[RECYCLER]) - grid.count(RECYCLER)})
    return {"worlds": worlds, "side": SIDE, "min": MIN_PIECES}


view("tidy", _tidy_data, tap=_tap, clear=_clear)
