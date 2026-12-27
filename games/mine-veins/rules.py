"""Vein Survey: find the ore veins from the row and column totals. The rules module shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"cells": [[...]]}: 0 not decided, 1 ore, 2 rock, one row per list. Surveyed squares start filled and stay. The solver is veins.py."""

import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "face", "faces"
REWARD_TITLE, REWARD_TITLE_ONE = "Ore cabinet", "New sample"
UNKNOWN, ORE, ROCK = 0, 1, 2

LABELS = {
    "first_solve": "First Vein", "five_solves": "Steady Surveyor", "one_chapter": "A Whole Gallery", "half_way": "Halfway Down",
    "all_solved": "Master of the Lode", "own_hands": "By the Totals", "second_opinion": "Second Opinion",
    "every_gallery": "A Taste of Each", "five_deep": "Down to the Lode",
}
ABOUT = {
    "framing": "The mine's old maps are gone, but the survey marks remain: how much ore lies in each row and column of the rock face. Find the veins "
               "and the sample cabinet fills. The mine is invented.",
    "how": [
        "The number beside a row or above a column says how many of its squares hold ore.",
        "Ore lies in straight veins, across or down. The lengths to find are listed above the face.",
        "Veins never touch each other, not even at a corner.",
        "Tap a square to mark ore; switch to Rock (or right-click) to mark squares you know are bare. Surveyed squares are already filled in.",
        "Tap a total that is already met to fill the rest of that line with rock.",
        "Each face has exactly one layout that fits. Keys: arrows move, Enter acts, M switches ore and rock, U undoes, C clears, N next, H suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free, and a wrong mark costs nothing.",
               "No luck: every face has one answer, checked by trying every way to lay the veins.", "Every face is open from the start."],
}


def _solved_in(ids):
    def count(workshop):
        done = set(workshop.solved_ids)
        return sum(1 for c in workshop.chapters if any(level["id"] in done for level in c["levels"])) if ids is None \
            else sum(1 for i in ids if i in done)
    return count


EXTRA = [
    ("every_gallery", "Solve at least one face in every gallery.", len(CHAPTERS), _solved_in(None)),
    ("five_deep", "Solve all 5 faces of the deep lode.", 5, _solved_in([level["id"] for level in CHAPTERS[-1]["levels"]])),
]


def _size(level):
    return len(level["r"])


def _given(level):
    return {(r, c): ORE if v else ROCK for r, c, v in level["given"]}


def _ore(level):
    return {(r, c) for r, row in enumerate(level["solution"]) for c, ch in enumerate(row) if ch == "#"}


def start(level):
    size, given = _size(level), _given(level)
    return {"cells": [[given.get((r, c), UNKNOWN) for c in range(size)] for r in range(size)]}


def solved(level, work):
    return {(r, c) for r, row in enumerate(work["cells"]) for c, v in enumerate(row) if v == ORE} == _ore(level)


def _line(work, axis, i):
    cells = work["cells"]
    return [(i, c) for c in range(len(cells))] if axis == "r" else [(r, i) for r in range(len(cells))]


def move(level, work, request):
    what, size = request.get("do"), _size(level)
    if solved(level, work) and what in ("set", "line"):
        return None, "This face is solved. Clear to survey it again."
    cells = [list(row) for row in work["cells"]]
    if what == "set":
        r, c, to = request.get("r"), request.get("c"), request.get("to")
        if type(r) is not int or type(c) is not int or not (0 <= r < size and 0 <= c < size) or to not in (ORE, ROCK) or type(to) is not int:
            return None, "There is no such move."
        if (r, c) in _given(level):
            return None, "That square was already surveyed."
        cells[r][c] = UNKNOWN if cells[r][c] == to else to
        return {"cells": cells}, ["Cleared the mark.", "Marked ore.", "Marked rock."][cells[r][c]]
    if what == "line":
        axis, i = request.get("axis"), request.get("i")
        if axis not in ("r", "c") or type(i) is not int or not 0 <= i < size:
            return None, "There is no such line."
        line = _line(work, axis, i)
        if sum(cells[r][c] == ORE for r, c in line) != level[axis][i]:
            return None, "That total is not met yet."
        rest = [(r, c) for r, c in line if cells[r][c] == UNKNOWN]
        if not rest:
            return None, "That line is already filled in."
        for r, c in rest:
            cells[r][c] = ROCK
        return {"cells": cells}, "Filled the rest of the line with rock."
    return None, "There is no such move."


def clean(level, data):
    size = _size(level)
    if not isinstance(data, dict) or set(data) != {"cells"}:
        return None
    cells = data["cells"]
    if not isinstance(cells, list) or len(cells) != size:
        return None
    for row in cells:
        if not isinstance(row, list) or len(row) != size or not all(type(v) is int and v in (0, 1, 2) for v in row):
            return None
    if any(cells[r][c] != v for (r, c), v in _given(level).items()):
        return None
    return {"cells": [list(row) for row in cells]}


def answer(level, work):
    ore = _ore(level)
    return {"cells": [[ORE if (r, c) in ore else ROCK for c in range(_size(level))] for r in range(_size(level))]}


def _at(cell):
    return "row %d, column %d" % (cell[0] + 1, cell[1] + 1)


def _deduce(level, work):
    """(cell, ORE or ROCK, nudge, hint) by the simple counting rules, or None."""
    size, cells = _size(level), work["cells"]
    for axis, word in (("r", "row"), ("c", "column")):
        for i in range(size):
            line = _line(work, axis, i)
            free = [(r, c) for r, c in line if cells[r][c] == UNKNOWN]
            if not free:
                continue
            need = level[axis][i] - sum(cells[r][c] == ORE for r, c in line)
            look = "Look at %s %d, whose total is %d." % (word, i + 1, level[axis][i])
            if need == 0:
                return free[0], ROCK, look, "Its total is met, so the square at %s is rock." % _at(free[0])
            if need == len(free):
                return free[0], ORE, look, "Every square still open in it must be ore, so %s is ore." % _at(free[0])
    for r in range(size):
        for c in range(size):
            if cells[r][c] != ORE:
                continue
            for dr, dc in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                rr, cc = r + dr, c + dc
                if 0 <= rr < size and 0 <= cc < size and cells[rr][cc] == UNKNOWN:
                    return (rr, cc), ROCK, "Veins never touch at a corner.", "The square at %s touches ore at a corner, so it is rock." % _at((rr, cc))
    return None


def hint(level, work):
    ore, cells = _ore(level), work["cells"]
    wrong = [(r, c) for r, row in enumerate(cells) for c, v in enumerate(row) if (v == ORE and (r, c) not in ore) or (v == ROCK and (r, c) in ore)]
    if wrong:
        return {"nudge": "One of your marks does not fit.", "hint": "The mark at %s is wrong. Undo it or tap it again." % _at(wrong[0]),
                "answer": "Wrong marks: %s." % "; ".join(map(_at, wrong)), "marks": {"cells": [list(wrong[0])]}}
    missing = sorted(p for p in ore if cells[p[0]][p[1]] != ORE)
    whole = "Ore lies at: %s." % "; ".join(map(_at, sorted(ore)))
    found = _deduce(level, work)
    if found:
        cell, _, nudge, words = found
        return {"nudge": nudge, "hint": words, "answer": whole, "marks": {"cells": [list(cell)]}}
    cell = missing[0]
    return {"nudge": "Try each place a long vein could lie against the totals, starting near row %d." % (cell[0] + 1),
            "hint": "Only one way of laying the veins puts no total over, and it has ore at %s." % _at(cell), "answer": whole, "marks": {"cells": [list(cell)]}}


def status(level, work):
    total = sum(level["r"])
    if solved(level, work):
        return "Solved. All %d squares of ore are on the map." % total
    found = sum(v == ORE for row in work["cells"] for v in row)
    return "%d of %d squares of ore marked. Veins: %s." % (found, total, ", ".join(map(str, level["veins"])))


def board(level, work, marks):
    size, cells, given = _size(level), work["cells"], _given(level)
    totals = {}
    for axis in ("r", "c"):
        totals[axis] = [{"need": level[axis][i], "have": sum(cells[r][c] == ORE for r, c in _line(work, axis, i)),
                         "open": sum(cells[r][c] == UNKNOWN for r, c in _line(work, axis, i))} for i in range(size)]
    done = solved(level, work)
    shown = [["rock" if done and v != ORE else ("unknown", "ore", "rock")[v] for v in row] for row in cells]
    return {"size": size, "cells": shown, "given": sorted([r, c] for r, c in given), "rows": totals["r"], "cols": totals["c"],
            "veins": list(level["veins"]), "done": done, "marks": marks}
