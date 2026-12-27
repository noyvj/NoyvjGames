"""Pantry Fit: pack the larder so the most-used things are within reach. Rules module for shared/workshop_core.py; no DOM, no clock, no luck.

A board is {"at": [top left square or null, one per item]}. The fitting logic is pack.py."""

import levels
import pack

CHAPTERS = levels.CHAPTERS
THING, THINGS = "larder", "larders"
REWARD_TITLE, REWARD_TITLE_ONE = "Tidy larders", "New tidy larder"
BEST_WORDS = "with the least stretching"

LABELS = {
    "first_solve": "A Place for Everything", "five_solves": "Tidy Shelves", "one_chapter": "Whole Larder Wing", "half_way": "Half the Houses",
    "all_solved": "Master Packer", "own_hands": "My Own Order", "second_opinion": "Second Opinion", "best_one": "Right to Hand",
    "best_ten": "Barely a Stretch", "best_all": "No Stretching at All", "every_chapter": "Every Wing Visited", "cool_head": "Cool Stone Keeper",
}
ABOUT = {
    "framing": "The town's larders are in a muddle: jars used every day end up on the top shelf. Pack each one so the busy things are near the hand. "
               "The households and foods are invented, and nothing here is food safety advice.",
    "how": [
        "Tap an item in the basket, then tap the square where its top left corner should go. Tap a stored item to take it out.",
        "Each row has a reach number: 0 is at hand, higher rows are more of a stretch. An item costs its uses a day times its easiest row.",
        "Keep the total stretch at or under the number on the card. A best result has the least stretch there is.",
        "Some items must stand on the cool stone rows, and strong-smelling things may not stand beside mild ones.",
        "Keys: arrows move across the shelves, U undoes, C clears, N goes to the next larder, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every larder is proved to pack within its number.",
               "Every larder is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _cool(workshop):
    return sum(1 for i in workshop.solved_ids if any(x["tag"] == "cool" for x in workshop.by_id[i]["items"]))


EXTRA = [("every_chapter", "Pack a larder in every chapter.", 4, _visited), ("cool_head", "Pack 5 larders that have something to keep cool.", 5, _cool)]


def start(level):
    return {"at": [None] * len(level["items"])}


def solved(level, work):
    at = work["at"]
    return None not in at and not pack.breaks(level, at) and pack.stretch(level, at) <= level["limit"]


def _taken(level, at, skip=None):
    return {s: i for i, spot in enumerate(at) if spot is not None and i != skip for s in pack.cells(level, i, spot)}


def move(level, work, request):
    count = len(level["items"])
    at, do, i = list(work["at"]), request.get("do"), request.get("item")
    if type(i) is not int or not 0 <= i < count:
        return None, "There is no such item."
    name = level["items"][i]["name"]
    if do == "lift":
        if at[i] is None:
            return None, "That is still in the basket."
        at[i] = None
        return {"at": at}, "%s is back in the basket." % name.capitalize()
    spot = request.get("spot")
    if do != "place" or type(spot) is not int:
        return None, "There is no such move."
    squares = pack.cells(level, i, spot)
    if squares is None:
        return None, "%s does not fit there: it would stick out." % name.capitalize()
    if set(squares) & set(_taken(level, at, skip=i)):
        return None, "Something is already standing there."
    if at[i] == spot:
        return None, "It is already there."
    at[i] = spot
    broken = [why for j, why in pack.breaks(level, at) if j == i or name in why]
    return {"at": at}, "Stored, but %s." % broken[0] if broken else "%s stored." % name.capitalize()


def clean(level, data):
    count = len(level["items"])
    if not isinstance(data, dict) or set(data) != {"at"} or not isinstance(data["at"], list) or len(data["at"]) != count:
        return None
    seen = set()
    for i, spot in enumerate(data["at"]):
        if spot is None:
            continue
        squares = pack.cells(level, i, spot) if type(spot) is int else None
        if squares is None or seen & set(squares):
            return None
        seen |= set(squares)
    return {"at": list(data["at"])}


def answer(level, work):
    return {"at": list(level["answer"])}


def score(level, work):
    return pack.stretch(level, work["at"])


def par(level):
    return pack.stretch(level, level["answer"])


def score_words(level, work):
    return "Stretch %d; the card allows %d, and the least possible is %d." % (score(level, work), level["limit"], par(level))


def where(level, spot):
    r, c = divmod(spot, level["cols"])
    return "row %d, column %d" % (r + 1, c + 1)


def status(level, work):
    at = work["at"]
    if solved(level, work):
        return "Everything is put away within reach."
    stored = sum(s is not None for s in at)
    text = "%d of %d stored. Stretch %d of %d allowed." % (stored, len(at), pack.stretch(level, at), level["limit"])
    broken = pack.breaks(level, at)
    return text + (" " + broken[0][1].capitalize() + "." if broken else "")


def hint(level, work):
    goal, at, items = level["answer"], work["at"], level["items"]
    wrong = [i for i in range(len(items)) if at[i] != goal[i]] or [0]
    i = max(wrong, key=lambda j: (items[j]["tag"] != "", items[j]["uses"] * items[j]["w"] * items[j]["h"]))
    busiest = max(items, key=lambda x: x["uses"])["name"]
    return {"nudge": "Think about %s first: it is used the most each day." % busiest,
            "hint": "In a best packing, %s has its corner at %s." % (items[i]["name"], where(level, goal[i])),
            "answer": "; ".join("%s at %s" % (x["name"], where(level, goal[j])) for j, x in enumerate(items)) + ".",
            "marks": {"item": i, "spot": goal[i]}}


def board(level, work, marks):
    at = work["at"]
    taken = _taken(level, at)
    items = [dict(x, id=i, at=at[i], stretch=None if at[i] is None else pack.stretch_of(level, i, at[i])) for i, x in enumerate(level["items"])]
    squares = [taken.get(s) for s in range(level["rows"] * level["cols"])]
    return {"rows": level["rows"], "cols": level["cols"], "reach": level["reach"], "cool": level["cool"], "items": items, "squares": squares,
            "stretch": pack.stretch(level, at), "limit": level["limit"], "broken": [why for _, why in pack.breaks(level, at)], "marks": marks}
