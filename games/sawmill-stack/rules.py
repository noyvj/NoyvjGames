"""Log Stack: stack uneven logs in a cradle so nothing tips. The rules module shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"pile": [[log, left column, flipped], ...]} in the order the logs were laid. The balance rule is physics.py."""

import levels
import physics

CHAPTERS = levels.CHAPTERS
THING, THINGS = "woodpile", "woodpiles"
REWARD_TITLE, REWARD_TITLE_ONE = "Woodpiles", "New woodpile"
BEST_WORDS = "as low as it can go"
LETTERS = "ABCDEFGHIJ"

LABELS = {
    "first_solve": "First Stack", "five_solves": "Steady Stacker", "one_chapter": "A Full Row", "half_way": "Halfway through Winter",
    "all_solved": "Master Stacker", "own_hands": "Good Eye", "second_opinion": "Second Opinion", "best_one": "Low and Steady",
    "best_ten": "Ten Tidy Piles", "best_all": "Nothing to Spare",
}
ABOUT = {
    "framing": "The woodcutter has a heap of uneven logs and a cradle by the sawmill wall. Stack every log so the pile stands, and it becomes one "
               "more woodpile for the winter. The woodcutter and the woodpiles are invented.",
    "how": [
        "Pick a log from the yard, flip it if you like, then tap a column of the cradle. The log drops until it meets the ground or a log.",
        "Each square of a log shows its weight. A heavy end pulls the balance point towards it.",
        "A log rests its weight, and whatever presses on it, on the outer squares that hold it. Its balance point (the small triangle) must stay "
        "between those squares' outer edges, never right on an edge. A move that would tip anything is not allowed.",
        "Tap a log with nothing on top of it to lift it out again.",
        "Stack every log without going above the cradle's height. The best piles are as low as possible.",
        "Keys: arrows move across the cradle, F flips the chosen log, U undoes, C clears, N goes to the next woodpile, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every woodpile is proved stackable by a solver.",
               "Every woodpile is open from the start."],
}


def _done(level, pile):
    return len(pile) == len(level["logs"])


def start(level):
    return {"pile": []}


def solved(level, work):
    return _done(level, work["pile"]) and physics.steady(level["logs"], work["pile"], level["width"], level["height"])


def score(level, work):
    return physics.height_of(level["logs"], work["pile"])


def par(level):
    return level["par"]


def score_words(level, work):
    if not work["pile"]:
        return "The lowest possible pile here is %d high." % level["par"]
    return "Your pile is %d high; all the logs can be stacked %d high." % (score(level, work), level["par"])


def _where(level, pile, i):
    return next((n for n, e in enumerate(pile) if e[0] == i), None)


def _on_top(level, pile, n):
    """Positions of the logs resting on the log at position n."""
    laid, grid = physics.cells_of(level["logs"], pile)
    row, col, _, weights = laid[n]
    return sorted({grid[(row + 1, c)] for c in range(col, col + len(weights)) if (row + 1, c) in grid})


def move(level, work, request):
    logs, width, height = level["logs"], level["width"], level["height"]
    pile = [list(e) for e in work["pile"]]
    i, what = request.get("log"), request.get("do")
    if type(i) is not int or not 0 <= i < len(logs):
        return None, "There is no such log."
    name = LETTERS[i]
    at = _where(level, pile, i)
    if what == "lift":
        if at is None:
            return None, "Log %s is still in the yard." % name
        above = _on_top(level, pile, at)
        if above:
            return None, "Log %s has log %s resting on it. Lift that one first." % (name, LETTERS[pile[above[0]][0]])
        left = pile[:at] + pile[at + 1:]
        tips = physics.balance(logs, left)[1]
        if tips:
            return None, "Lifting log %s would tip log %s." % (name, LETTERS[left[tips[0]][0]])
        if not physics.steady(logs, left, width, height):
            return None, "Lift the logs laid after log %s first." % name
        return {"pile": left}, "Log %s is back in the yard." % name
    if what != "drop":
        return None, "There is no such move."
    col, flip = request.get("col"), request.get("flip")
    if type(col) is not int or type(flip) is not int or flip not in (0, 1) or not 0 <= col < width:
        return None, "There is no such move."
    if at is not None:
        return None, "Log %s is already in the cradle." % name
    col = min(col, width - len(logs[i]))
    new = pile + [[i, col, flip]]
    if physics.height_of(logs, new) > height:
        return None, "Log %s would sit above the cradle there." % name
    tips = physics.balance(logs, new)[1]
    if tips:
        return None, "That would tip log %s. Try another column, or flip it." % LETTERS[new[tips[0]][0]]
    return {"pile": new}, "Log %s is laid." % name


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"pile"} or not isinstance(data["pile"], list) or len(data["pile"]) > len(level["logs"]):
        return None
    pile = []
    for entry in data["pile"]:
        if not isinstance(entry, list) or len(entry) != 3 or not all(type(v) is int for v in entry):
            return None
        pile.append(list(entry))
    if not physics.steady(level["logs"], pile, level["width"], level["height"]):
        return None
    return {"pile": pile}


def _finish(level, pile, height):
    """A full pile that begins with these entries, or None. The stored answer is used when the pile is already its beginning."""
    answer_pile = level["answer"]
    if pile == answer_pile[:len(pile)] and physics.height_of(level["logs"], answer_pile) <= height:
        return [list(e) for e in answer_pile]
    return physics.solve(level["logs"], level["width"], height, pile, limit=6000)


def solution(level, work):
    """(a full pile, how many of the present logs it keeps)."""
    pile = work["pile"]
    for height in (level["par"], level["height"]):
        found = _finish(level, pile, height)
        if found:
            return found, len(pile)
    for keep in range(len(pile) - 1, -1, -1):
        found = _finish(level, pile[:keep], level["par"])
        if found:
            return found, keep
    return [list(e) for e in level["answer"]], 0


def answer(level, work):
    return {"pile": solution(level, work)[0]}


def _words(level, entry):
    i, col, flip = entry
    turned = ", flipped" if flip else ""
    return "log %s%s with its left end in column %d" % (LETTERS[i], turned, col + 1)


def hint(level, work):
    found, keep = solution(level, work)
    pile = work["pile"]
    if keep < len(pile):
        i = pile[-1][0]
        return {"nudge": "This pile cannot be finished as it stands. Look at the last log you laid.",
                "hint": "Lift log %s and try somewhere else." % LETTERS[i],
                "answer": "Lift back to %d logs, then lay: %s." % (keep, "; ".join(_words(level, e) for e in found[keep:])),
                "marks": {"log": i, "cells": []}}
    nxt = found[len(pile)]
    laid, _ = physics.cells_of(level["logs"], found[:len(pile) + 1])
    row, col, _, weights = laid[-1]
    return {"nudge": "Think about log %s next." % LETTERS[nxt[0]],
            "hint": "Lay %s (the dashed squares)." % _words(level, nxt),
            "answer": "Lay %s." % "; then ".join(_words(level, e) for e in found[len(pile):]),
            "marks": {"log": nxt[0], "cells": [[row, c] for c in range(col, col + len(weights))]}}


def status(level, work):
    pile = work["pile"]
    if solved(level, work):
        return "Every log is stacked and the pile stands, %d high." % score(level, work)
    return "%d of %d logs stacked, %d high. The cradle takes %d rows." % (len(pile), len(level["logs"]), score(level, work), level["height"])


def board(level, work, marks):
    logs, pile = level["logs"], work["pile"]
    laid, grid = physics.cells_of(logs, pile)
    centres = physics.balance(logs, pile)[0]
    cells = []
    for shown in range(level["height"] - 1, -1, -1):        # top row first, as it is drawn
        line = []
        for c in range(level["width"]):
            if (shown, c) not in grid:
                line.append({"row": shown})
                continue
            n = grid[(shown, c)]
            row, col, _, weights = laid[n]
            i = pile[n][0]
            centre = centres[n]
            point = min(int(centre), col + len(weights) - 1)
            line.append({"row": shown, "log": i, "letter": LETTERS[i], "weight": weights[c - col], "first": c == col,
                         "last": c == col + len(weights) - 1, "point": c == point, "tone": i % 4})
        cells.append(line)
    used = {e[0] for e in pile}
    rack = [{"id": i, "letter": LETTERS[i], "weights": list(w), "placed": i in used, "flip": any(e[0] == i and e[2] for e in pile), "tone": i % 4} for i, w in enumerate(logs)]
    return {"rows": level["height"], "cols": level["width"], "cells": cells, "logs": rack, "marks": marks}
