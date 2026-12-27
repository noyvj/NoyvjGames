"""Replanting Map: plant saplings on the stumps without closing the cabin's paths to the forest edge. The rules module shared/workshop_core.py
drives; no DOM, no clock, no luck.

A board is {"planted": [[row, col], ...]} sorted. The land, its rules and the solver are forest.py."""

import forest
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "clearing", "clearings"
REWARD_TITLE, REWARD_TITLE_ONE = "Replanted groves", "New grove"
BEST_WORDS = "with as many saplings as the ground allows"

LABELS = {
    "first_solve": "First Saplings", "five_solves": "Green Fingers", "one_chapter": "A Whole Valley", "half_way": "Halfway round the Cabin",
    "all_solved": "Keeper of the Forest", "own_hands": "Walked the Land", "second_opinion": "Second Opinion", "best_one": "Full Grove",
    "best_ten": "Ten Full Groves", "best_all": "Not a Stump Spare",
}
ABOUT = {
    "framing": "The woodcutter has felled what was needed and now the stumps want saplings, without shutting the cabin in. The woodcutter, the cabin "
               "and the forest are invented.",
    "how": [
        "Tap a stump to plant a sapling; tap a sapling to take it up again.",
        "Plant at least the number shown. Saplings never stand side by side (up, down, left or right); corners are fine.",
        "The cabin keeps a walking path to every trail marker. The dotted squares show the paths that are still open.",
        "A post stone's number says exactly how many saplings stand in the eight squares around it.",
        "The best planting puts in as many saplings as the ground allows.",
        "Keys: arrows move across the map, Enter plants, U undoes, C clears, N goes to the next clearing, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: pull up any sapling, undo and clear are free.",
               "No luck: every clearing is proved plantable by a solver.", "Every clearing is open from the start."],
}


def _set(work):
    return {tuple(p) for p in work["planted"]}


def _board(planted):
    return {"planted": [list(p) for p in sorted(planted)]}


def start(level):
    return {"planted": []}


def solved(level, work):
    planted = _set(work)
    return len(planted) >= level["need"] and forest.fits(level["map"], planted)


def score(level, work):
    return level["max"] - len(work["planted"])


def par(level):
    return 0


def score_words(level, work):
    return "%d sapling%s planted; the ground can take %d." % (len(work["planted"]), "" if len(work["planted"]) == 1 else "s", level["max"])


def move(level, work, request):
    r, c = request.get("r"), request.get("c")
    grid = level["map"]
    if request.get("do") != "toggle" or type(r) is not int or type(c) is not int or not (0 <= r < len(grid) and 0 <= c < len(grid[0])):
        return None, "There is no such move."
    if grid[r][c] != "s":
        return None, "Saplings only go on stumps."
    planted = _set(work)
    if (r, c) in planted:
        planted.discard((r, c))
        return _board(planted), "Sapling taken up."
    planted.add((r, c))
    return _board(planted), "Planted."


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"planted"} or not isinstance(data["planted"], list):
        return None
    stumps = set(forest.cells(level["map"], "s"))
    planted = set()
    for p in data["planted"]:
        if not isinstance(p, list) or len(p) != 2 or not all(type(v) is int for v in p) or tuple(p) not in stumps or tuple(p) in planted:
            return None
        planted.add(tuple(p))
    return _board(planted)


def _plan(level, planted):
    """(a full planting, how many of the present saplings it keeps, the saplings it takes up)."""
    keep = set()
    found = forest.solve(level["map"], planted, level["max"]) or forest.solve(level["map"], planted, level["need"])
    if found:
        return found, set(planted), []
    for cell in sorted(planted):
        if forest.solve(level["map"], keep | {cell}, level["need"]):
            keep.add(cell)
    drop = sorted(planted - keep)
    return forest.solve(level["map"], keep, level["max"]) or forest.solve(level["map"], keep, level["need"]), keep, drop


def answer(level, work):
    planted = _set(work)
    found = forest.solve(level["map"], planted, level["max"]) or forest.solve(level["map"], (), level["max"])
    return _board(found)


def _at(cell):
    return "row %d, column %d" % (cell[0] + 1, cell[1] + 1)


def hint(level, work):
    planted = _set(work)
    found, keep, drop = _plan(level, planted)
    if drop:
        return {"nudge": "Something planted now stands in the way of finishing.",
                "hint": "Take up the sapling at %s." % _at(drop[0]),
                "answer": "Take up: %s. Then plant: %s." % ("; ".join(map(_at, drop)), "; ".join(map(_at, sorted(found - keep)))),
                "marks": {"cells": [list(drop[0])]}}
    waiting = sorted(found - planted)
    if not waiting:
        return {"nudge": "Look at the paths and the post stones.", "hint": "Nothing more can be added here.", "answer": "Nothing more can be added.", "marks": {}}
    nxt = waiting[0]
    return {"nudge": "Look around row %d. A sapling can go there without closing a path." % (nxt[0] + 1),
            "hint": "Plant at %s (dashed)." % _at(nxt),
            "answer": "Plant at: %s." % "; ".join(map(_at, waiting)),
            "marks": {"cells": [list(nxt)]}}


def status(level, work):
    planted = _set(work)
    n = len(planted)
    problems = []
    if forest.crowded(planted):
        problems.append("some saplings stand side by side")
    cut = forest.trails(level["map"], planted)[1]
    if cut:
        problems.append("%d trail marker%s cut off" % (len(cut), " is" if len(cut) == 1 else "s are"))
    wrong = sum(1 for _, want, have in forest.counts(level["map"], planted) if want != have)
    if wrong:
        problems.append("%d post stone%s not met" % (wrong, " is" if wrong == 1 else "s are"))
    line = "%d sapling%s planted, at least %d needed." % (n, "" if n == 1 else "s", level["need"])
    if solved(level, work):
        return "The clearing is replanted and every path is open."
    return line + (" But " + ", and ".join(problems) + "." if problems else "")


def board(level, work, marks):
    grid, planted = level["map"], _set(work)
    path, cut = forest.trails(grid, planted)
    crowd = set(forest.crowded(planted))
    posts = {cell: (want, have) for cell, want, have in forest.counts(grid, planted)}
    out = []
    for r, row in enumerate(grid):
        line = []
        for c, ch in enumerate(row):
            cell = {"kind": {".": "open", "s": "stump", "t": "tree", "r": "rock", "C": "cabin", "E": "marker"}.get(ch, "post")}
            if (r, c) in planted:
                cell["planted"] = True
                cell["crowded"] = (r, c) in crowd
            if (r, c) in path and cell["kind"] in ("open", "stump"):
                cell["path"] = True
            if (r, c) in cut:
                cell["cut"] = True
            if (r, c) in posts:
                cell["want"], cell["have"] = posts[(r, c)]
            line.append(cell)
        out.append(line)
    return {"rows": len(grid), "cols": len(grid[0]), "cells": out, "need": level["need"], "count": len(planted), "marks": marks}
