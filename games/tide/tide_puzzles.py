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
