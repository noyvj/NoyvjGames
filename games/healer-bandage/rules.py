"""Neat Wrap: cover every square of a shape with one bandage. Rules module for shared/workshop_core.py; no DOM, no clock, no luck.

A board is {"path": [squares from the pin, in order]}. The path rules and the search are wrap.py."""

import levels
import wrap

CHAPTERS = levels.CHAPTERS
THING, THINGS = "wrap", "wraps"
REWARD_TITLE, REWARD_TITLE_ONE = "Mended friends", "Another friend mended"
BEST_WORDS = "with the fewest turns"

LABELS = {
    "first_solve": "First Dressing", "five_solves": "Steady Hands", "one_chapter": "Whole Shelf of Linen", "half_way": "Half the Visitors",
    "all_solved": "Nothing Left Unbound", "own_hands": "My Own Knots", "second_opinion": "Second Opinion", "best_one": "Neat as a Pin",
    "best_ten": "Barely a Crease", "best_all": "Not One Extra Turn", "every_chapter": "Every Kind of Hurt", "knotted": "Knot Keeper",
}
ABOUT = {
    "framing": "Small friends of the forest arrive with scraped wings, cracked pots and sore paws. Wrap each one so every square is covered once. "
               "It is a path puzzle, not first aid advice.",
    "how": [
        "The bandage starts at the pin. Tap a square next to its end to wrap over it.",
        "Tap any wrapped square to unwind back to it. No square is wrapped twice.",
        "A splint square (=) must be crossed straight. A joint square (L) must be where the bandage turns. Knots (1, 2, 3) are passed in order.",
        "A tuck square (T) must be the very last one.",
        "Any whole wrap counts. A best result uses the fewest turns there are.",
        "Keys: arrows move between squares, Enter wraps, Backspace unwinds one, U undoes, C clears, N next, H suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo, unwind and clear are free.", "No luck: every shape is proved to have a whole wrap.",
               "Every wrap is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _knotted(workshop):
    return sum(1 for i in workshop.solved_ids if workshop.by_id[i]["knots"])


EXTRA = [("every_chapter", "Finish a wrap in every chapter.", 4, _visited), ("knotted", "Finish 5 wraps that have knots.", 5, _knotted)]


def start(level):
    return {"path": [level["start"]]}


def solved(level, work):
    return wrap.whole(level, work["path"])


def where(level, square):
    r, c = divmod(square, level["cols"])
    return "row %d, column %d" % (r + 1, c + 1)


def move(level, work, request):
    path, square = list(work["path"]), request.get("cell")
    if request.get("do") != "tap" or type(square) is not int or square not in level["cells"]:
        return None, "There is no such move."
    if square in path:
        keep = path.index(square) + 1
        if keep == len(path):
            return None, "That is already the end of the bandage."
        return {"path": path[:keep]}, "Unwound back to %s." % where(level, square)
    if not wrap.adjacent(level, path[-1], square):
        return None, "The bandage can only go to a square next to its end."
    path.append(square)
    wrong = wrap.breaks(level, path)
    if wrong:
        return {"path": path}, "Wrapped, but %s." % wrong[0]
    return {"path": path}, "Wrapped %d of %d." % (len(path), len(level["cells"]))


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"path"} or not isinstance(data["path"], list) or not data["path"]:
        return None
    path = data["path"]
    if any(type(s) is not int or s not in level["cells"] for s in path) or path[0] != level["start"] or len(set(path)) != len(path):
        return None
    if any(not wrap.adjacent(level, a, b) for a, b in zip(path, path[1:])):
        return None
    return {"path": list(path)}


def _shared(a, b):
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return n


def _goal(level, path):
    """The fewest-turn wrap that keeps the most of `path`: there can be more than one, and the stored one is preferred."""
    goal = level["answer"]
    if path == goal[:len(path)]:
        return goal
    best = [p for p in wrap.solutions(level) if wrap.turns(p) == level["par"]] or [goal]
    return max(best, key=lambda p: (_shared(path, p), p == goal))


def answer(level, work):
    return {"path": list(_goal(level, work["path"]))}


def score(level, work):
    return wrap.turns(work["path"])


def par(level):
    return level["par"]


def score_words(level, work):
    return "%d turn%s so far; the fewest possible for the whole wrap is %d." % (score(level, work), "" if score(level, work) == 1 else "s", par(level))


def status(level, work):
    path = work["path"]
    if solved(level, work):
        return "Snug and whole. Off they go."
    wrong = wrap.breaks(level, path)
    text = "%d of %d squares wrapped." % (len(path), len(level["cells"]))
    if not wrong and len(path) == len(level["cells"]):
        wrong = ["the last square cannot be a splint, a joint or anything but the tuck"]
    return text + (" %s." % (wrong[0][0].upper() + wrong[0][1:]) if wrong else "")


def _directions(level, path):
    names = {-level["cols"]: "up", level["cols"]: "down", -1: "left", 1: "right"}
    runs = []
    for a, b in zip(path, path[1:]):
        name = names[b - a]
        if runs and runs[-1][0] == name:
            runs[-1][1] += 1
        else:
            runs.append([name, 1])
    return ", ".join("%s %d" % (n, k) for n, k in runs)


def hint(level, work):
    path = work["path"]
    goal = _goal(level, path)
    same = _shared(path, goal)
    near = wrap.neighbours(level)
    ends = [s for s in level["cells"] if len(near[s]) == 1 and s != level["start"]]
    if ends:
        nudge = "The square at %s has only one way in, so think about finishing there." % where(level, ends[0])
    elif level["straight"] or level["turn"]:
        nudge = "Each splint or joint fixes which two squares the bandage uses around it. Start your thinking there."
    else:
        nudge = "Cover the edges and corners as you pass: a square left behind is hard to get back to."
    step = goal[min(same, len(goal) - 1)]
    lead = "Your first %s a best wrap. " % ("square follows" if same == 1 else "%d squares follow" % same)
    if same < len(path):
        lead += "To finish with the fewest turns, unwind to %s. " % where(level, goal[same - 1])
    return {"nudge": nudge, "hint": lead + "The next square is %s." % where(level, step),
            "answer": "From the pin: %s." % _directions(level, goal), "marks": {"cell": step}}


def board(level, work, marks):
    path = work["path"]
    return {"rows": level["rows"], "cols": level["cols"], "cells": level["cells"], "start": level["start"], "end": level["end"],
            "straight": level["straight"], "turn": level["turn"], "knots": level["knots"], "path": path, "turns": wrap.turns(path),
            "broken": wrap.breaks(level, path), "marks": marks}
