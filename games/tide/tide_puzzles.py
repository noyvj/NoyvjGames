"""Puzzle shed, part 1: the acid balance board (R4-PI-13). Every solve counts on the shelf."""

from tide_keep import button, has_keep, hget, keep_add, keep_ids, note, section
from tide_model_coast import ACID_BOOST

TICK = "\u2713 "
ACID_SIZE = 4
# Each level is the set of taps that scrambles a solved board, so it is solvable by tapping the same squares again.
ACID_LEVELS = ((5,), (0, 10), (3, 6, 9), (1, 2, 13, 14), (0, 3, 5, 10, 12, 15), (1, 4, 6, 7, 11, 12, 14))


def acid_neighbours(index):
    row, col = divmod(index, ACID_SIZE)
    out = [index]
    for r, c in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)):
        if 0 <= r < ACID_SIZE and 0 <= c < ACID_SIZE:
            out.append(r * ACID_SIZE + c)
    return out


def acid_tap(board, index):
    """Adding carbonate here swaps the tile and its neighbours between acid and balanced."""
    for i in acid_neighbours(index):
        board[i] ^= 1


def acid_start(level):
    board = [0] * (ACID_SIZE * ACID_SIZE)
    for index in ACID_LEVELS[level]:
        acid_tap(board, index)
    return board


_acid = {"level": 0, "board": acid_start(0), "moves": 0}


def acid_body(state):
    board = _acid["board"]
    level = _acid["level"]
    levels = "".join(button("acid", "level", (TICK if has_keep("acid", str(i)) else "") + str(i + 1), arg=i, pressed=i == level)
                     for i in range(len(ACID_LEVELS)))
    cells = "".join(
        button("acid", "tap", "H\u207a" if tile else "CO\u2083\u00b2\u207b", arg=i, cls="secondary acid-cell acid-cell--" + ("acid" if tile else "ok"),
               title=f"Square {i + 1}: {'acid' if tile else 'balanced'}")
        for i, tile in enumerate(board))
    solved = not any(board)
    status = (f"Balanced in {_acid['moves']} taps. Every acid ion has met a carbonate partner." if solved
              else f"{sum(board)} acid squares left. Taps: {_acid['moves']}.")
    boost = ("The one-off boost has been used this run." if hget(state, "acid_boost")
             else f"Solving a board lowers your water's acidity by {ACID_BOOST:g}, once per run.")
    return (f'<div class="hb-row" role="group" aria-label="Level">{levels}</div>'
            f'<div class="acid-board" role="group" aria-label="Carbonate board">{cells}</div>'
            + note(status) + f'<div class="hb-row">{button("acid", "reset", "Start this board again")}</div>'
            + note(boost) + note(f"Boards balanced: {len(keep_ids('acid'))} of {len(ACID_LEVELS)}."))


def acid_act(state, name, arg):
    if name == "level" and arg.isdigit() and int(arg) < len(ACID_LEVELS):
        _acid.update(level=int(arg), board=acid_start(int(arg)), moves=0)
        return f"Level {int(arg) + 1}."
    if name == "reset":
        _acid.update(board=acid_start(_acid["level"]), moves=0)
        return "Board reset."
    if name != "tap" or not arg.isdigit() or int(arg) >= len(_acid["board"]):
        return ""
    if not any(_acid["board"]):
        return "This board is already balanced."
    acid_tap(_acid["board"], int(arg))
    _acid["moves"] += 1
    if any(_acid["board"]):
        return f"{sum(_acid['board'])} acid squares left."
    keep_add("acid", str(_acid["level"]))
    return "Balanced! " + ("The water recovered a little." if state.take_acid_boost() else "No boost this time.")


section("acid", "puzzles", "Acid balance board", "Tap a square to add carbonate there and next to it: it swaps acid and balanced. Clear every H\u207a.", acid_body, acid_act)


# ---- R4-PI-14 drain lines ----------------------------------------------------
# Each puzzle is stored as its own solution: one string of row/column pairs per line. Together they cover the 5 by 5 town.
DRAIN_SIZE = 5
DRAIN_PUZZLES = (
    ("3121203040414243", "443433", "322223", "2414040313120201001011"),
    ("3132222111", "0100102030", "4041424344342414040302", "12132333"),
    ("3121111000010203", "0414131222", "232434", "444333", "324241403020"),
    ("1312222333323130", "2021111000", "01020304", "14243444", "43424140"),
    ("44434241", "4030312111", "121323223233", "342414", "04030201001020"),
    ("02030414131211", "01001020", "213130", "404142", "4344342423", "223233"),
)
DRAIN_LETTERS = "ABCDEF"


def drain_cells(text):
    return [int(text[i]) * DRAIN_SIZE + int(text[i + 1]) for i in range(0, len(text), 2)]


def drain_ends(puzzle):
    """{cell: line number} for both ends of every line."""
    ends = {}
    for line, text in enumerate(DRAIN_PUZZLES[puzzle]):
        cells = drain_cells(text)
        ends[cells[0]] = ends[cells[-1]] = line
    return ends


def adjacent(a, b):
    (r1, c1), (r2, c2) = divmod(a, DRAIN_SIZE), divmod(b, DRAIN_SIZE)
    return abs(r1 - r2) + abs(c1 - c2) == 1


_drain = {"puzzle": 0, "paths": {}, "active": None}


def line_done(puzzle, path):
    ends = drain_ends(puzzle)
    return len(path) > 1 and ends.get(path[0]) is not None and ends.get(path[-1]) == ends.get(path[0]) and path[0] != path[-1]


def drain_solved():
    paths = _drain["paths"]
    lines = DRAIN_PUZZLES[_drain["puzzle"]]
    if not all(line_done(_drain["puzzle"], paths.get(i, [])) for i in range(len(lines))):
        return False
    return len({cell for path in paths.values() for cell in path}) == DRAIN_SIZE * DRAIN_SIZE


def drain_tap(cell):
    """Tap an end to start its line; tap a neighbour to carry it on; tap the line itself to cut it back."""
    puzzle, paths, active = _drain["puzzle"], _drain["paths"], _drain["active"]
    ends = drain_ends(puzzle)
    if active is not None:
        path = paths.get(active, [])
        if cell in path:
            paths[active] = path[: path.index(cell) + 1]
            return True
        if path and adjacent(path[-1], cell) and not line_done(puzzle, path):
            taken = any(cell in other for i, other in paths.items() if i != active)
            if not taken and ends.get(cell, active) == active:
                path.append(cell)
                return True
    if cell in ends:
        _drain["active"] = ends[cell]
        paths[ends[cell]] = [cell]
        return True
    for line, path in paths.items():
        if cell in path:
            _drain["active"] = line
            paths[line] = path[: path.index(cell) + 1]
            return True
    return False


def drain_body(state):
    puzzle, paths = _drain["puzzle"], _drain["paths"]
    ends = drain_ends(puzzle)
    owner = {cell: line for line, path in paths.items() for cell in path}
    picks = "".join(button("drain", "puzzle", (TICK if has_keep("drain", str(i)) else "") + str(i + 1), arg=i, pressed=i == puzzle)
                    for i in range(len(DRAIN_PUZZLES)))
    cells = []
    for cell in range(DRAIN_SIZE * DRAIN_SIZE):
        line = ends.get(cell, owner.get(cell))
        label = "" if line is None else DRAIN_LETTERS[line]
        if cell in ends:
            label = "\u25c9" + label
        where = f"Row {cell // DRAIN_SIZE + 1}, column {cell % DRAIN_SIZE + 1}: "
        what = ("empty" if line is None else f"{'drain mouth' if cell in ends else 'pipe'} {DRAIN_LETTERS[line]}")
        kind = "" if line is None else f" drain-cell--{line}" + (" drain-cell--end" if cell in ends else "")
        cells.append(button("drain", "tap", label or "\u00b7", arg=cell, cls=f"secondary drain-cell{kind}", title=where + what))
    solved = drain_solved()
    status = ("Every drain is connected and no ground is left undrained." if solved else
              "Tap a drain mouth, then tap squares next to it, until you reach its partner letter. Fill every square.")
    boost = ("A boost is waiting: the next storm or heavy rain costs a third less." if hget(state, "drain_boost")
             else "Solving a town lowers the next storm's damage by a third.")
    return (f'<div class="hb-row" role="group" aria-label="Town">{picks}</div>'
            f'<div class="drain-board" role="group" aria-label="Town grid">{"".join(cells)}</div>'
            + note(status) + f'<div class="hb-row">{button("drain", "clear", "Clear the pipes")}</div>'
            + note(boost) + note(f"Towns drained: {len(keep_ids('drain'))} of {len(DRAIN_PUZZLES)}."))


def drain_act(state, name, arg):
    if name == "puzzle" and arg.isdigit() and int(arg) < len(DRAIN_PUZZLES):
        _drain.update(puzzle=int(arg), paths={}, active=None)
        return f"Town {int(arg) + 1}."
    if name == "clear":
        _drain.update(paths={}, active=None)
        return "Pipes cleared."
    if name != "tap" or not arg.isdigit() or int(arg) >= DRAIN_SIZE * DRAIN_SIZE or drain_solved():
        return ""
    drain_tap(int(arg))
    if drain_solved():
        keep_add("drain", str(_drain["puzzle"]))
        state.take_drain_boost()
        return "All drains connected!"
    line = _drain["active"]
    return f"Pipe {DRAIN_LETTERS[line]}." if line is not None else ""


section("drain", "puzzles", "Drain lines", "Join each pair of drain mouths so floodwater can leave town. Pipes may not cross.", drain_body, drain_act)
