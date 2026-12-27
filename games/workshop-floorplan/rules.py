"""Floor Plan: lay the rooms inside the house so each has the door, the light and the neighbours it needs. Rules module for
shared/workshop_core.py; no DOM, no clock, no luck.

A board is {"placed": {"room index": [row, col, turned]}}: (row, col) is the room's top-left square; turned swaps its height and width."""

import levels
import plans

CHAPTERS = levels.CHAPTERS
THING, THINGS = "plan", "plans"
REWARD_TITLE, REWARD_TITLE_ONE = "Finished houses", "New house plan finished"
BEST_WORDS = "with the household's wish granted"
LETTERS = "ABCDEFGHIJ"

LABELS = {
    "first_solve": "A Roof and a Door", "five_solves": "Chalk on the Floor", "one_chapter": "A Whole Street", "half_way": "Halfway to a Village",
    "all_solved": "Master Architect", "own_hands": "Drawn Freehand", "second_opinion": "Second Opinion", "best_one": "Just as They Wished",
    "best_ten": "Good Neighbour", "best_all": "A Town of Happy Houses", "daylight": "Daylight", "great_house": "Great House",
}
EXTRA = (
    ("daylight", "Solve a plan where a room needs a window.", 1,
     lambda w: sum(1 for i in w.solved_ids if w.by_id[i]["windows"])),
    ("great_house", "Solve one of the great houses.", 1, lambda w: sum(1 for i in w.solved_ids if i.startswith("f"))),
)
ABOUT = {
    "framing": "Families are coming to live in the settlement and the builder needs a floor plan for each house before a single post goes in. "
               "Each room has a size and says what it needs. The families are invented.",
    "how": [
        "Pick a room from the list, turn it if you like, then tap the floor square where its top-left corner should go.",
        "Tap a laid room to lift it again. Rooms never overlap, and nothing is built on the passage.",
        "Every room must be laid and every need kept: a door means a side on the passage, light means a side with a window, "
        "beside means two rooms share a wall.",
        "Each house also has one wish. Solving counts without it; granting it too is the best result. Squares left over are cupboards.",
        "Keys: arrows move across the floor, R turns the chosen room, U undoes, C clears, N goes to the next plan, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every house is proved buildable, wish and all.",
               "Every plan is open from the start."],
}


def start(level):
    return {"placed": {}}


def squares(level, index, place):
    r, c, turned = place
    return plans.rectangle(level, index, turned, r, c)


def laid(level, work):
    return {int(k): squares(level, int(k), v) for k, v in work["placed"].items()}


def _free(level, taken, cells):
    return all(plans.cell(level, r, c) == "#" and (r, c) not in taken for r, c in cells)


def _taken(level, placed, but=None):
    return {s for k, v in placed.items() if k != but for s in squares(level, int(k), v)}


def fit(level, placed, index, turned, r, c):
    """Where the room goes when square (r, c) is tapped: its top-left there if it fits, else any of its squares there."""
    taken = _taken(level, placed, str(index))
    for dr, dc in ((y, x) for y, x in plans.rectangle(level, index, turned, 0, 0)):
        at = [r - dr, c - dc, turned]
        if _free(level, taken, squares(level, index, at)):
            return at
    return None


def solved(level, work):
    if len(work["placed"]) != len(level["rooms"]):
        return False
    placed = laid(level, work)
    return all(plans.need_met(level, i, need, placed) for i, need in plans.all_needs(level))


def move(level, work, request):
    placed = dict(work["placed"])
    index, what = request.get("room"), request.get("do")
    if type(index) is not int or not 0 <= index < len(level["rooms"]):
        return None, "There is no such room."
    name, key = level["rooms"][index][0], str(index)
    if what == "lift":
        if key not in placed:
            return None, "That room is not on the floor yet."
        del placed[key]
        return {"placed": placed}, "%s lifted." % name
    turned, r, c = request.get("turned"), request.get("r"), request.get("c")
    if what != "place" or not all(type(v) is int for v in (turned, r, c)) or turned not in (0, 1):
        return None, "There is no such move."
    at = fit(level, placed, index, turned, r, c)
    if at is None:
        return None, "The %s does not fit there." % name.lower()
    placed[key] = at
    return {"placed": placed}, "%s laid." % name


def clean(level, data):
    placed = data.get("placed") if isinstance(data, dict) else None
    if not isinstance(placed, dict):
        return None
    out, taken = {}, set()
    for key, place in placed.items():
        if (key not in [str(i) for i in range(len(level["rooms"]))] or not isinstance(place, list) or len(place) != 3
                or not all(type(v) is int for v in place) or place[2] not in (0, 1)):
            return None
        cells = squares(level, int(key), place)
        if not _free(level, taken, cells):
            return None
        taken |= set(cells)
        out[key] = list(place)
    return {"placed": out}


def wish_met(level, work):
    return plans.need_met(level, level["wish"][0], level["wish"][1:], laid(level, work)) is True


def score(level, work):
    return 0 if wish_met(level, work) else 1


def par(level):
    return 0


def room_name(level, index):
    return "%s (%s)" % (level["rooms"][index][0], LETTERS[index])


def need_words(level, need):
    if need[0] == "door":
        return "a door onto the passage"
    if need[0] == "light":
        return "a window"
    if need[0] == "corner":
        return "a corner of the house"
    other = room_name(level, need[1])
    return "beside the %s" % other if need[0] == "near" else "not touching the %s" % other


def wish_words(level):
    need = level["wish"][1:]
    name = room_name(level, level["wish"][0])
    if need[0] in ("door", "light", "corner"):
        return "Put the %s by %s." % (name, {"light": "a window", "corner": "a corner of the house", "door": "the passage"}[need[0]])
    other = room_name(level, need[1])
    return ("Put the %s beside the %s." if need[0] == "near" else "Keep the %s and the %s apart.") % (name, other)


def score_words(level, work):
    state = ""
    if solved(level, work):
        state = " Granted." if wish_met(level, work) else " Not this time."
    return "The household's wish: %s%s" % (wish_words(level), state)


def status(level, work):
    if solved(level, work):
        return "Every room has what it needs."
    placed = laid(level, work)
    unmet = sum(1 for i, need in plans.all_needs(level) if plans.need_met(level, i, need, placed) is False)
    words = "%d of %d rooms laid." % (len(placed), len(level["rooms"]))
    if unmet:
        words += " %d need%s not met." % (unmet, "" if unmet == 1 else "s")
    return words


def place_of(level, index, cells):
    cells = sorted(tuple(s) for s in cells)
    for turned in (0, 1):
        at = [cells[0][0], cells[0][1], turned]
        if sorted(squares(level, index, at)) == cells:
            return at
    raise ValueError("not this room")


def answer(level, work):
    return {"placed": {str(i): place_of(level, i, cells) for i, cells in enumerate(level["answer"])}}


def _completion(level, placed):
    """A finished house that keeps what is already laid, the wish included when it can be."""
    found = plans.solve(level, placed, wish=True) or plans.solve(level, placed)
    return found[0] if found else None


def _spot(cells):
    r, c = sorted(cells)[0]
    return "row %d, column %d" % (r + 1, c + 1)


def hint(level, work):
    words = " ".join("%s from %s." % (room_name(level, i), _spot(cells)) for i, cells in enumerate(level["answer"]))
    placed = laid(level, work)
    found = _completion(level, placed)
    if found is not None:
        index = min((i for i in found if i not in placed), key=lambda i: (-len(level["rooms"][i][3]), -len(found[i]), i))
        return {"nudge": "Lay the %s next: it is one of the fussiest." % room_name(level, index),
                "hint": "The %s goes on the dashed squares, from %s." % (room_name(level, index), _spot(found[index])),
                "answer": words, "marks": {"room": index, "cells": [list(s) for s in found[index]]}}
    for index in sorted(placed, key=lambda i: (len(placed[i]), i)):
        if _completion(level, {k: v for k, v in placed.items() if k != index}) is not None:
            return {"nudge": "One room on the floor is in the way.", "hint": "Lift the %s." % room_name(level, index), "answer": words,
                    "marks": {"room": index, "cells": [list(s) for s in placed[index]]}}
    return {"nudge": "Several rooms are in the wrong place.", "hint": "Clear the floor and start with the room that has most needs.",
            "answer": words, "marks": {}}


def board(level, work, marks):
    placed = laid(level, work)
    taken = {s: i for i, cells in placed.items() for s in cells}
    cells = []
    for r, row in enumerate(level["plan"]):
        line = []
        for c, ch in enumerate(row):
            if ch == ".":
                line.append(None)
                continue
            line.append({"passage": ch == "=", "room": taken.get((r, c), -1),
                         "windows": [side for y, x, side in level["windows"] if (y, x) == (r, c)]})
        cells.append(line)
    rooms = []
    for i, (name, height, width, needs) in enumerate(level["rooms"]):
        rooms.append({"id": i, "letter": LETTERS[i], "name": name, "height": height, "width": width, "placed": i in placed,
                      "turned": work["placed"].get(str(i), [0, 0, 0])[2],
                      "needs": [{"text": need_words(level, need), "met": plans.need_met(level, i, need, placed)} for need in needs]})
    return {"rows": len(level["plan"]), "cols": len(level["plan"][0]), "cells": cells, "rooms": rooms, "marks": marks,
            "wish": {"text": wish_words(level), "kept": wish_met(level, work)}}
