"""Air Ways: turn duct sections until the fans' air reaches every working room. The rules module shared/workshop_core.py drives; no DOM, no clock, no
luck.

A board is {"spin": [[quarter turns from the plan's start]], "pins": [[r, c]], "turned": presses made}. The solver is ducts.py."""

import ducts
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "plan", "plans"
REWARD_TITLE, REWARD_TITLE_ONE = "Aired rooms", "Fresh air"
BEST_WORDS = "with no spare turns"
MOST_TURNS = 9999

LABELS = {
    "first_solve": "First Breath", "five_solves": "Fan Hand", "one_chapter": "A Whole Level", "half_way": "Halfway Aired",
    "all_solved": "Master of the Air", "own_hands": "By Feel", "second_opinion": "Second Opinion", "best_one": "Not a Turn Wasted",
    "best_ten": "Ten Clean Plans", "best_all": "Every Turn Counted",
}
ABOUT = {
    "framing": "The fans still run, but the duct sections have been knocked round. Turn them until the air reaches every working room. The mine is "
               "invented.",
    "how": [
        "Tap a duct section to turn it a quarter turn clockwise.",
        "Air runs from a fan through ends that meet. A section with air in it is bright and marked with ~.",
        "The plan is sound when no end is left open and every section has air. Each plan has exactly one way to do it.",
        "Switch to Pin (or right-click) to hold a section you are sure of. A pinned section cannot be turned.",
        "The best result uses the fewest turns. Undo takes a turn back off the count.",
        "Keys: arrows move, Enter acts, M switches turning and pinning, U undoes, C clears, N next, H suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: an open end is only a mark, and undo and clear are free.",
               "No luck: every plan has one answer, checked by trying every turn.", "Every plan is open from the start."],
}


def _plan(level, work):
    return [[ducts.turn(m, start + spin) for m, start, spin in zip(row, starts, spins)]
            for row, starts, spins in zip(level["ducts"], level["start"], work["spin"])]


def _fans(level):
    return [(r, c) for r, row in enumerate(level["map"]) for c, ch in enumerate(row) if ch == "F"]


def _cells(level):
    return [(r, c) for r, row in enumerate(level["ducts"]) for c, m in enumerate(row) if m]


def start(level):
    return {"spin": [[0] * len(row) for row in level["ducts"]], "pins": [], "turned": 0}


def solved(level, work):
    plan = _plan(level, work)
    return not ducts.leaks(plan) and len(ducts.reached(plan, _fans(level))) == len(_cells(level))


def score(level, work):
    return work["turned"]


def _needed(level, work):
    """{cell: quarter turns still wanted} against the one sound plan."""
    plan = _plan(level, work)
    return {(r, c): ducts.least_turns(plan[r][c], level["ducts"][r][c]) for r, c in _cells(level) if plan[r][c] != level["ducts"][r][c]}


def par(level):
    return sum(_needed(level, start(level)).values())


def score_words(level, work):
    return "%d turn%s made. The fewest possible is %d." % (work["turned"], "" if work["turned"] == 1 else "s", par(level))


def move(level, work, request):
    what, r, c, ducts_ = request.get("do"), request.get("r"), request.get("c"), level["ducts"]
    if what not in ("turn", "pin") or type(r) is not int or type(c) is not int or not (0 <= r < len(ducts_) and 0 <= c < len(ducts_[0])):
        return None, "There is no such move."
    if not ducts_[r][c]:
        return None, "That is solid rock."
    pins = {tuple(p) for p in work["pins"]}
    new = {"spin": [list(row) for row in work["spin"]], "pins": work["pins"], "turned": work["turned"]}
    if what == "pin":
        pins ^= {(r, c)}
        new["pins"] = [list(p) for p in sorted(pins)]
        return new, "Pinned." if (r, c) in pins else "Pin taken out."
    if solved(level, work):
        return None, "The air is flowing. Clear to turn them again."
    if (r, c) in pins:
        return None, "That section is pinned. Take the pin out first."
    new["spin"][r][c] = (new["spin"][r][c] + 1) % 4
    new["turned"] = min(new["turned"] + 1, MOST_TURNS)
    return new, "Turned."


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"spin", "pins", "turned"}:
        return None
    spin, pins, turned = data["spin"], data["pins"], data["turned"]
    rows, cols = len(level["ducts"]), len(level["ducts"][0])
    if not isinstance(spin, list) or len(spin) != rows or not all(isinstance(row, list) and len(row) == cols for row in spin):
        return None
    if not all(type(v) is int and 0 <= v <= 3 and (level["ducts"][r][c] or not v) for r, row in enumerate(spin) for c, v in enumerate(row)):
        return None
    if type(turned) is not int or not 0 <= turned <= MOST_TURNS or not isinstance(pins, list):
        return None
    cells = set(_cells(level))
    held = set()
    for p in pins:
        if not isinstance(p, list) or len(p) != 2 or not all(type(v) is int for v in p) or tuple(p) not in cells or tuple(p) in held:
            return None
        held.add(tuple(p))
    return {"spin": [list(row) for row in spin], "pins": [list(p) for p in sorted(held)], "turned": turned}


def answer(level, work):
    spin = [list(row) for row in work["spin"]]
    needed = _needed(level, work)
    for (r, c), k in needed.items():
        spin[r][c] = (spin[r][c] + k) % 4
    return {"spin": spin, "pins": [], "turned": min(work["turned"] + sum(needed.values()), MOST_TURNS)}


def _at(cell):
    return "row %d, column %d" % (cell[0] + 1, cell[1] + 1)


def _sides(mask):
    words = [w for bit, w in ((ducts.N, "north"), (ducts.E, "east"), (ducts.S, "south"), (ducts.W, "west")) if mask & bit]
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def hint(level, work):
    needed = _needed(level, work)
    order = [cell for cell in ducts.reached(level["ducts"], _fans(level)) if cell in needed]
    if not order:
        return {"nudge": "Every section is in place.", "hint": "Nothing more is needed.", "answer": "Nothing is left to turn.", "marks": {}}
    cell = order[0]
    held = " Take its pin out first." if list(cell) in work["pins"] else ""
    return {"nudge": "Follow the air out from a fan: look at row %d." % (cell[0] + 1),
            "hint": "The section at %s should point %s.%s" % (_at(cell), _sides(level["ducts"][cell[0]][cell[1]]), held),
            "answer": "Turns still wanted: %s." % "; ".join("%s: %d" % (_at(c), needed[c]) for c in order), "marks": {"cells": [list(cell)]}}


def status(level, work):
    plan = _plan(level, work)
    total, lit, open_ = len(_cells(level)), len(ducts.reached(plan, _fans(level))), len(ducts.leaks(plan))
    if solved(level, work):
        return "The air is flowing to every room."
    return "Air reaches %d of %d sections. %d open end%s." % (lit, total, open_, "" if open_ == 1 else "s")


def board(level, work, marks):
    plan = _plan(level, work)
    lit, leaking, pins = set(ducts.reached(plan, _fans(level))), ducts.leaks(plan), {tuple(p) for p in work["pins"]}
    cells = []
    for r, row in enumerate(level["map"]):
        line = []
        for c, ch in enumerate(row):
            if ch == "#":
                line.append({"kind": "rock"})
                continue
            line.append({"kind": {"F": "fan", "R": "room", ".": "duct"}[ch], "ends": plan[r][c], "sides": _sides(plan[r][c]), "air": (r, c) in lit,
                         "open": [side for at, side in leaking if at == (r, c)], "pinned": (r, c) in pins})
        cells.append(line)
    return {"rows": len(cells), "cols": len(cells[0]), "cells": cells, "done": solved(level, work), "marks": marks}
