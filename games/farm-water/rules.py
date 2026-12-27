"""Dry Furrows: dig channels from the spring so every bed gets water, with limited channel. The rules module shared/workshop_core.py drives; no DOM,
no clock, no luck.

A board is {"dug": [[r, c], ...]}. How water runs, and the shortest channels, are water.py."""

import levels
import water

CHAPTERS = levels.CHAPTERS
THING, THINGS = "plot", "plots"
REWARD_TITLE, REWARD_TITLE_ONE = "Watered plots", "Water running"
BEST_WORDS = "with the least channel"

LABELS = {
    "first_solve": "First Trickle", "five_solves": "Ditch Digger", "one_chapter": "A Whole Field", "half_way": "Half the Valley Green",
    "all_solved": "Water Keeper", "own_hands": "Your Own Furrows", "second_opinion": "Second Opinion", "best_one": "Not a Spade Wasted",
    "best_ten": "Ten Lean Ditches", "best_all": "The Thriftiest Farm",
}
ABOUT = {
    "framing": "The beds are dry and there is one spring. Every length of channel costs digging, so make each one count. The farm is invented.",
    "how": [
        "Tap bare ground to dig a channel square. Tap it again to fill it in.",
        "Water runs from the spring along channels that touch side to side. A bed is watered when a full channel, or the spring, is beside it.",
        "On terraced plots each square has a height. Water only runs level or downhill.",
        "You have a set length of channel. Using less is better.",
        "Keys: arrows move, Enter digs or fills, U undoes, C clears, N next, H suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing wilts: a dry bed just waits.", "No luck: every plot has a checked answer.", "Every plot is open from the start."],
}


def _heights(level):
    return level.get("heights")


def _dug(work):
    return {(r, c) for r, c in work["dug"]}


def _pack(dug):
    return {"dug": [list(cell) for cell in sorted(dug)]}


def start(level):
    return {"dug": []}


def solved(level, work):
    dug = _dug(work)
    return len(dug) <= level["stock"] and len(water.watered(level["map"], _heights(level), dug)) == len(water.find(level["map"], "B"))


def score(level, work):
    return len(work["dug"])


def par(level):
    return len(level["solution"])


def score_words(level, work):
    return "%d channel square%s dug. The leanest way takes %d." % (len(work["dug"]), "" if len(work["dug"]) == 1 else "s", par(level))


def move(level, work, request):
    what, r, c, plot = request.get("do"), request.get("r"), request.get("c"), level["map"]
    if what != "dig" or type(r) is not int or type(c) is not int or not (0 <= r < len(plot) and 0 <= c < len(plot[0])):
        return None, "There is no such move."
    if plot[r][c] != ".":
        return None, {"#": "That is solid rock.", "B": "That is a bed. Dig beside it.", "S": "That is the spring. Dig beside it."}[plot[r][c]]
    dug = _dug(work)
    if (r, c) in dug:
        dug.discard((r, c))
        return _pack(dug), "Filled in."
    if len(dug) >= level["stock"]:
        return None, "No channel left. Fill a square in first."
    dug.add((r, c))
    return _pack(dug), "Dug."


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"dug"} or not isinstance(data["dug"], list) or len(data["dug"]) > level["stock"]:
        return None
    plot, dug = level["map"], set()
    for p in data["dug"]:
        if not isinstance(p, list) or len(p) != 2 or not all(type(v) is int for v in p):
            return None
        r, c = p
        if not (0 <= r < len(plot) and 0 <= c < len(plot[0])) or plot[r][c] != "." or (r, c) in dug:
            return None
        dug.add((r, c))
    return _pack(dug)


def answer(level, work):
    return _pack({(r, c) for r, c in level["solution"]})


def _at(cell):
    return "row %d, column %d" % (cell[0] + 1, cell[1] + 1)


def hint(level, work):
    dug, good = _dug(work), _dug(answer(level, work))
    order = water.flow(level["map"], _heights(level), good)
    whole = "A shortest way to dig: %s." % "; ".join(_at(cell) for cell in order)
    spare = sorted(dug - good)
    if spare:
        return {"nudge": "Some of your digging is off the leanest way I know.", "hint": "Fill in %s." % _at(spare[0]), "answer": whole,
                "marks": {"cells": [list(spare[0])]}}
    waiting = [cell for cell in order if cell not in dug]
    if not waiting:
        return {"nudge": "The channels are dug.", "hint": "Nothing more is needed.", "answer": whole, "marks": {}}
    cell = waiting[0]
    return {"nudge": "Look at %s." % _at(cell), "hint": "Dig there, so the water can carry on.", "answer": whole, "marks": {"cells": [list(cell)]}}


def status(level, work):
    if solved(level, work):
        return "Every bed is watered."
    dug = _dug(work)
    dry = len(dug) - len(water.flow(level["map"], _heights(level), dug))
    words = "%d of %d beds watered. %d channel square%s left." % (len(water.watered(level["map"], _heights(level), dug)),
                                                                len(water.find(level["map"], "B")), level["stock"] - len(dug),
                                                                "" if level["stock"] - len(dug) == 1 else "s")
    return words + (" %d dug square%s still dry." % (dry, " is" if dry == 1 else "s are") if dry else "")


def board(level, work, marks):
    plot, heights, dug = level["map"], _heights(level), _dug(work)
    wet = set(water.flow(plot, heights, dug))
    fed = water.watered(plot, heights, dug)
    cells = []
    for r, row in enumerate(plot):
        line = []
        for c, ch in enumerate(row):
            cell = {"kind": {"#": "rock", "B": "bed", "S": "spring", ".": "ground"}[ch], "height": int(heights[r][c]) if heights else None}
            if (r, c) in dug:
                cell.update(kind="channel", wet=(r, c) in wet)
            if ch == "B":
                cell["watered"] = (r, c) in fed
            if cell["kind"] in ("channel", "spring"):
                cell["joins"] = [i for i, (dr, dc) in enumerate(((-1, 0), (0, 1), (1, 0), (0, -1)))
                                 if 0 <= r + dr < len(plot) and 0 <= c + dc < len(row) and ((r + dr, c + dc) in dug or plot[r + dr][c + dc] == "S")]
            line.append(cell)
        cells.append(line)
    return {"rows": len(plot), "cols": len(plot[0]), "cells": cells, "left": level["stock"] - len(dug), "terraced": bool(heights),
            "done": solved(level, work), "marks": marks}
