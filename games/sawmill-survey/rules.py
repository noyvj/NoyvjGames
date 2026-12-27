"""Forest Survey: walk the fog and mark every tree using the numbers around you. The rules module shared/workshop_core.py drives; no DOM, no
clock, no luck.

A board is {"open": [[r, c]...], "marks": [[r, c]...], "bumps": walks into a tree}. The wood and the logic solver are woods.py."""

import levels
import woods

CHAPTERS = levels.CHAPTERS
THING, THINGS = "wood", "woods"
REWARD_TITLE, REWARD_TITLE_ONE = "Forest map", "New page of the map"
BEST_WORDS = "without a wrong step"
MOST_BUMPS = 999

LABELS = {
    "first_solve": "First Survey", "five_solves": "Fog Walker", "one_chapter": "A Whole Quarter", "half_way": "Halfway across the Map",
    "all_solved": "Master Surveyor", "own_hands": "By the Numbers", "second_opinion": "Second Opinion", "best_one": "Sure Footed",
    "best_ten": "Ten Quiet Walks", "best_all": "Not One Bump",
}
ABOUT = {
    "framing": "Fog lies over the woods past the sawmill. Walk the clear squares and mark where the trees stand, and the woodcutter's map fills in. "
               "The woods and the map are invented.",
    "how": [
        "A number says how many trees stand in the eight squares around it, corners included.",
        "Walk onto a square you are sure is clear. A square with no trees around it opens its neighbours too.",
        "Mark a square you are sure holds a tree: switch to Mark tree, or right-click.",
        "Walking into a tree costs nothing but the clean record: it gets marked and you carry on.",
        "A wood is surveyed when every clear square has been walked. Every wood can be finished by reasoning alone.",
        "Keys: arrows move, Enter acts, M switches between walking and marking, U undoes, C clears, N goes to the next wood, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: a bumped tree is only a mark, and undo and clear are free.",
               "No luck: every wood is finished by a logic-only solver, so there is never a guess.", "Every wood is open from the start."],
}


def _pairs(cells):
    return [list(c) for c in sorted(cells)]


def _set(pairs):
    return {tuple(p) for p in pairs}


def _begin(level):
    return woods.flood(level["map"], level["start"], set())


def start(level):
    return {"open": _pairs(_begin(level)), "marks": [], "bumps": 0}


def _clear_ground(level):
    return set(woods.land(level["map"])) - woods.trees(level["map"])


def solved(level, work):
    return _set(work["open"]) == _clear_ground(level)


def score(level, work):
    return work["bumps"]


def par(level):
    return 0


def score_words(level, work):
    n = work["bumps"]
    return "No tree bumped so far." if not n else "%d tree%s bumped. Clear the wood and walk it again for a clean survey." % (n, "" if n == 1 else "s")


def move(level, work, request):
    what, r, c = request.get("do"), request.get("r"), request.get("c")
    wood = level["map"]
    if what not in ("walk", "mark") or type(r) is not int or type(c) is not int or not (0 <= r < len(wood) and 0 <= c < len(wood[0])):
        return None, "There is no such move."
    cell = (r, c)
    if wood[r][c] == "~":
        return None, "That is a pond."
    opened, marks = _set(work["open"]), _set(work["marks"])
    if cell in opened:
        return None, "You have walked there already."
    if solved(level, work):
        return None, "This wood is surveyed. Clear to walk it again."
    bumps = work["bumps"]
    if what == "mark":
        marks ^= {cell}
        message = "Marked a tree." if cell in marks else "Mark taken off."
    elif cell in marks:
        return None, "That square is marked. Take the mark off first."
    elif wood[r][c] == "T":
        marks.add(cell)
        bumps = min(bumps + 1, MOST_BUMPS)
        message = "A tree. You bump into it and mark it."
    else:
        opened = woods.flood(wood, cell, opened)
        marks -= opened
        message = "%d around." % woods.number(wood, cell) if woods.number(wood, cell) else "Open ground."
    return {"open": _pairs(opened), "marks": _pairs(marks), "bumps": bumps}, message


def _cells(value):
    if not isinstance(value, list):
        return None
    out = set()
    for p in value:
        if not isinstance(p, list) or len(p) != 2 or not all(type(v) is int for v in p) or tuple(p) in out:
            return None
        out.add(tuple(p))
    return out


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"open", "marks", "bumps"}:
        return None
    opened, marks, bumps = _cells(data["open"]), _cells(data["marks"]), data["bumps"]
    if opened is None or marks is None or type(bumps) is not int or not 0 <= bumps <= MOST_BUMPS:
        return None
    if not _begin(level) <= opened or not opened <= _clear_ground(level) or not marks <= set(woods.land(level["map"])) - opened:
        return None
    return {"open": _pairs(opened), "marks": _pairs(marks), "bumps": bumps}


def answer(level, work):
    return {"open": _pairs(_clear_ground(level)), "marks": _pairs(woods.trees(level["map"])), "bumps": work["bumps"]}


def _at(cell):
    return "row %d, column %d" % (cell[0] + 1, cell[1] + 1)


def hint(level, work):
    wood, opened, marks = level["map"], _set(work["open"]), _set(work["marks"])
    wrong = sorted(marks - woods.trees(wood))
    if wrong:
        return {"nudge": "One of your marks does not fit the numbers.", "hint": "There is no tree at %s. Take that mark off." % _at(wrong[0]),
                "answer": "No tree at: %s." % "; ".join(map(_at, wrong)), "marks": {"cells": [list(wrong[0])]}}
    clear, standing = woods.next_clear(wood, opened)
    found = clear or standing
    if not found:
        return {"nudge": "Every clear square has been walked.", "hint": "Nothing is left to find.", "answer": "Nothing is left to find.", "marks": {}}
    cell = sorted(found)[0]
    source = found[cell]
    nudge = "Count how many trees are left in the whole wood." if source is None else "Look closely at the %d at %s." % (woods.number(wood, source), _at(source))
    if clear:
        words, rest = "The square at %s is clear to walk." % _at(cell), "Safe to walk: %s." % "; ".join(map(_at, sorted(clear)))
    else:
        words, rest = "A tree stands at %s." % _at(cell), "Trees at: %s." % "; ".join(map(_at, sorted(standing)))
    proved = sorted(set(standing) - marks) if clear else []
    if proved:
        rest += " The numbers also prove trees at: %s." % "; ".join(map(_at, proved))
    return {"nudge": nudge, "hint": words, "answer": rest, "marks": {"cells": [list(cell)]}}


def status(level, work):
    total, found = len(woods.trees(level["map"])), len(work["marks"])
    if solved(level, work):
        return "Surveyed. All %d trees are on the map." % total
    return "%d of %d clear squares walked. %d trees stand here; you have %d mark%s." % (
        len(work["open"]), len(_clear_ground(level)), total, found, "" if found == 1 else "s")


def board(level, work, marks):
    wood, opened, marked, done = level["map"], _set(work["open"]), _set(work["marks"]), solved(level, work)
    out = []
    for r, row in enumerate(wood):
        line = []
        for c, ch in enumerate(row):
            if ch == "~":
                line.append({"kind": "pond"})
            elif (r, c) in opened:
                line.append({"kind": "open", "n": woods.number(wood, (r, c))})
            elif (r, c) in marked or (done and ch == "T"):
                line.append({"kind": "tree"})
            else:
                line.append({"kind": "fog"})
        out.append(line)
    return {"rows": len(wood), "cols": len(wood[0]), "cells": out, "done": done, "marks": marks}
