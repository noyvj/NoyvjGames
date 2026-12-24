"""Circuit Playground -- the hint ladder for a job: a nudge, then half of a working board drawn faint, then the whole board with a
button that places it. Each rung only opens when asked; a job finished with any rung still counts."""

import board as boards
import render

MAX_RUNG = 3
TOP_RUNG = {"easy": 3, "normal": 3, "hard": 2}   # AN-17: the highest rung the ladder opens at each difficulty (Hard has no answer step)


def half(board):
    """The first half of a board's parts (by space) and the wires among them."""
    keep = sorted(board.parts)[: (len(board.parts) + 1) // 2]
    out = boards.Board()
    out.parts = {s: board.parts[s].copy() for s in keep}
    out.wires = [w for w in board.wires if all(boards.split(t)[0] in keep for t in w)]
    return out


def view(job, rung, cols, top=MAX_RUNG):
    rung = min(rung, top)
    out = {"rung": rung, "can_ask": rung < top, "nudge": "", "ghost": "", "lines": [], "place": rung >= MAX_RUNG}
    if rung >= 1:
        out["nudge"] = job["nudge"]
    if rung >= 2:
        whole = boards.from_text(job["ref"])
        shown = whole if rung >= MAX_RUNG else half(whole)
        out["ghost"] = render.ghost_svg(shown, cols)
        out["lines"] = render.describe(shown)
    return out
