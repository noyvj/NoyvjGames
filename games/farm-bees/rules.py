"""Bee Rounds: send a few bees from flower to flower so every flower is pollinated. The rules module shared/workshop_core.py drives; no DOM, no clock,
no luck.

A board is {"flights": [[bee, r, c], ...]} in the order flown. Where a bee may fly, and the shortest rounds, are bees.py."""

import bees
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "round", "rounds"
REWARD_TITLE, REWARD_TITLE_ONE = "Honey jars", "Honey in the jar"
BEST_WORDS = "with the shortest flying"

LABELS = {
    "first_solve": "First Pollen", "five_solves": "Bee Friend", "one_chapter": "A Whole Meadow", "half_way": "Halfway Through Summer",
    "all_solved": "Keeper of the Hives", "own_hands": "Your Own Waggle", "second_opinion": "Second Opinion", "best_one": "Beeline",
    "best_ten": "Ten Straight Ways", "best_all": "The Thriftiest Swarm",
}
ABOUT = {
    "framing": "The flowers are open and there are only a few bees. Plan who flies where, so nothing is missed. The garden is invented.",
    "how": [
        "Pick a bee, then tap a flower it can reach. It flies there and pollinates it.",
        "A bee flies in a straight line along a row or column, no further than its reach, and never through a hedge. It may pass over flowers.",
        "Each flower is visited once. In later gardens a flower marked 2 opens only after its partner marked 1 has pollen.",
        "Some gardens give each bee a set number of flights.",
        "Keys: arrows move, Enter flies, 1 2 3 pick a bee, U undoes, C clears, N next, H suggestion.",
    ],
    "pledge": ["Nothing is timed.", "No bee is ever hurt or lost: undo sends it back.", "No luck: every garden has a checked round.",
               "Every garden is open from the start."],
}

_GARDENS = {}


def _garden(level):
    if level["id"] not in _GARDENS:
        _GARDENS[level["id"]] = bees.Garden(level)
    return _GARDENS[level["id"]]


def start(level):
    return {"flights": []}


def solved(level, work):
    garden = _garden(level)
    state = garden.state(work["flights"])
    return state is not None and state[0] == garden.full


def score(level, work):
    return _garden(level).length(work["flights"])


def par(level):
    return _garden(level).length(level["solution"])


def score_words(level, work):
    return "%d squares flown. The shortest round is %d." % (score(level, work), par(level))


def move(level, work, request):
    what, bee, r, c = request.get("do"), request.get("bee"), request.get("r"), request.get("c")
    garden = _garden(level)
    plot = level["map"]
    if what != "fly" or not all(type(v) is int for v in (bee, r, c)) or not (0 <= bee < len(garden.hives) and 0 <= r < len(plot) and 0 <= c < len(plot[0])):
        return None, "There is no such move."
    if (r, c) not in garden.index:
        return None, "There is no flower there."
    flights = [list(f) for f in work["flights"]]
    done, at, left = garden.state(flights)
    target = garden.index[(r, c)]
    if done >> target & 1:
        return None, "That flower has had its visit."
    if left and left[bee] < 1:
        return None, "Bee %d has no flights left." % (bee + 1)
    if all(i != target for i, _ in garden.moves[at[bee]]):
        return None, "Bee %d cannot fly there in one straight line." % (bee + 1)
    if target in garden.after and not done >> garden.after[target] & 1:
        return None, "That flower is waiting for pollen from its partner."
    flights.append([bee, r, c])
    return {"flights": flights}, "Bee %d pollinates a flower." % (bee + 1)


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"flights"} or not isinstance(data["flights"], list) or len(data["flights"]) > 64:
        return None
    for f in data["flights"]:
        if not isinstance(f, list) or len(f) != 3 or not all(type(v) is int for v in f):
            return None
    if _garden(level).state(data["flights"]) is None:
        return None
    return {"flights": [list(f) for f in data["flights"]]}


def answer(level, work):
    return {"flights": [list(f) for f in level["solution"]]}


def _at(r, c):
    return "row %d, column %d" % (r + 1, c + 1)


def hint(level, work):
    garden = _garden(level)
    whole = "A shortest round: %s." % "; ".join("bee %d to %s" % (b + 1, _at(r, c)) for b, r, c in level["solution"])
    flights = work["flights"]
    plan = garden.round(flights)
    if plan is None:
        keep = len(flights) - 1
        while keep and garden.round(flights[:keep]) is None:
            keep -= 1
        back = len(flights) - keep
        return {"nudge": "From here not every flower can be reached.", "hint": "Undo %d flight%s." % (back, "" if back == 1 else "s"), "answer": whole, "marks": {}}
    if len(plan) == len(flights):
        return {"nudge": "Every flower has its pollen.", "hint": "Nothing more is needed.", "answer": whole, "marks": {}}
    bee, r, c = plan[len(flights)]
    return {"nudge": "Bee %d has somewhere good to go." % (bee + 1), "hint": "Send bee %d to %s." % (bee + 1, _at(r, c)), "answer": whole,
            "marks": {"cells": [[r, c]], "bee": bee}}


def status(level, work):
    garden = _garden(level)
    done, at, left = garden.state(work["flights"])
    if done == garden.full:
        return "Every flower has its pollen."
    words = "%d of %d flowers visited." % (bin(done).count("1"), len(garden.flowers))
    if garden.rest((done, at, left))[0] >= bees.BAD:
        words += " A flower is now out of reach: Undo helps."
    return words


def board(level, work, marks):
    garden = _garden(level)
    done, at, left = garden.state(work["flights"])
    points = garden.flowers + garden.hives
    bee_list, visited = [], {}
    for n, (bee, r, c) in enumerate(work["flights"], 1):
        visited[(r, c)] = (bee, n)
    for i, hive in enumerate(garden.hives):
        reach = [list(garden.flowers[t]) for t, _ in garden.moves[at[i]]
                 if not done >> t & 1 and not (t in garden.after and not done >> garden.after[t] & 1) and not (left and left[i] < 1)]
        path = [list(hive)] + [[r, c] for b, r, c in work["flights"] if b == i]
        bee_list.append({"at": list(points[at[i]]), "path": path, "reach": reach, "left": left[i] if left else None})
    pair_of = {}
    for n, (a, b) in enumerate(level.get("pairs", [])):
        pair_of[tuple(a)] = {"pair": "abc"[n], "order": 1}
        pair_of[tuple(b)] = {"pair": "abc"[n], "order": 2}
    cells = []
    for r, row in enumerate(level["map"]):
        line = []
        for c, ch in enumerate(row):
            cell = {"kind": {"F": "flower", "H": "hive", "#": "hedge", ".": "grass"}[ch]}
            if ch == "H":
                cell["bee"] = garden.hives.index((r, c))
            if ch == "F":
                cell.update(pair_of.get((r, c), {}))
                if (r, c) in visited:
                    cell["visit"] = {"bee": visited[(r, c)][0], "n": visited[(r, c)][1]}
            line.append(cell)
        cells.append(line)
    return {"rows": len(level["map"]), "cols": len(level["map"][0]), "cells": cells, "bees": bee_list, "reach": level["reach"],
            "done": done == garden.full, "marks": marks}
