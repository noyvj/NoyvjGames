"""Stones and Stems: set each stone and plant where the memories say. Rules module for shared/workshop_core.py; no DOM, no clock, no luck.

A board is {"at": [square or null, one per item]}. The clues and the search are plots.py."""

import levels
import plots

CHAPTERS = levels.CHAPTERS
THING, THINGS = "corner", "corners"
REWARD_TITLE, REWARD_TITLE_ONE = "Finished corners", "A finished corner"

LABELS = {
    "first_solve": "First Stone", "five_solves": "A Quiet Gardener", "one_chapter": "A Whole Walk", "half_way": "Half the Garden",
    "all_solved": "Keeper of Names", "own_hands": "From Memory", "second_opinion": "Second Opinion", "every_chapter": "Every Walk",
    "many_names": "Twenty Names",
}
ABOUT = {
    "framing": "Behind the shrine is a small garden where the town remembers those who are gone. Set each stone and plant the way the stories ask. "
               "The people are invented, and it belongs to no real faith.",
    "how": [
        "Tap a stone or plant in the basket, then tap an empty square. Tap one in the garden to take it back.",
        "Each memory shows a tick when it is kept, a cross when it is not and dots while something it names is still in the basket.",
        "Beside means touching by a side, not a corner. North is the top of the garden.",
        "Exactly one arrangement keeps every memory.",
        "Keys: arrows move across the garden, U undoes, C clears, N goes to the next corner, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every corner has exactly one arrangement.",
               "Every corner is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _names(workshop):
    return sum(sum(x["kind"] == "stone" for x in workshop.by_id[i]["items"]) for i in workshop.solved_ids)


EXTRA = [("every_chapter", "Finish a corner on every walk.", 4, _visited), ("many_names", "Set stones for 20 remembered names.", 20, _names)]


def start(level):
    return {"at": [None] * len(level["items"])}


def solved(level, work):
    return plots.all_kept(level, work["at"])


def where(level, square):
    r, c = divmod(square, level["cols"])
    return "row %d, column %d" % (r + 1, c + 1)


def move(level, work, request):
    items = level["items"]
    at, do, i = list(work["at"]), request.get("do"), request.get("item")
    if type(i) is not int or not 0 <= i < len(items):
        return None, "There is no such thing to plant."
    name = items[i]["name"]
    if do == "lift":
        if at[i] is None:
            return None, "That is still in the basket."
        at[i] = None
        return {"at": at}, "%s is back in the basket." % name
    square = request.get("spot")
    if do != "place" or type(square) is not int or not 0 <= square < level["rows"] * level["cols"]:
        return None, "There is no such move."
    if str(square) in level["features"]:
        return None, "Nothing can be set there: that is %s." % plots.FEATURE_WORDS[level["features"][str(square)]]
    if at[i] == square:
        return None, "It is already there."
    if square in at:
        return None, "Something is already set there."
    at[i] = square
    broken = any(plots.judge(level, c, at) == "broken" and i in (c.get("a"), c.get("b")) for c in level["clues"])
    return {"at": at}, "%s is set%s." % (name, ", but a memory says otherwise" if broken else "")


def clean(level, data):
    count, size = len(level["items"]), level["rows"] * level["cols"]
    if not isinstance(data, dict) or set(data) != {"at"} or not isinstance(data["at"], list) or len(data["at"]) != count:
        return None
    used = [s for s in data["at"] if s is not None]
    if any(type(s) is not int or not 0 <= s < size or str(s) in level["features"] for s in used) or len(set(used)) != len(used):
        return None
    return {"at": list(data["at"])}


def answer(level, work):
    return {"at": list(level["answer"])}


def status(level, work):
    if solved(level, work):
        return "Every memory is kept. The garden is quiet."
    at = work["at"]
    kept = sum(plots.judge(level, c, at) == "kept" for c in level["clues"])
    return "%d of %d set. %d of %d memories kept." % (sum(s is not None for s in at), len(at), kept, len(level["clues"]))


def hint(level, work):
    goal, at, items = level["answer"], work["at"], level["items"]
    wrong = [i for i in range(len(items)) if at[i] != goal[i]] or [0]
    about = lambda i: sum(i in (c.get("a"), c.get("b")) for c in level["clues"])
    i = max(wrong, key=lambda j: (about(j), -j))
    single = [c for c in level["clues"] if "a" in c and "b" not in c]
    nudge = ("Begin with a memory that names a place: " + plots.words(level, single[0])) if single else \
        "Take %s: it is named in the most memories." % items[i]["name"]
    return {"nudge": nudge, "hint": "%s belongs at %s." % (items[i]["name"], where(level, goal[i])),
            "answer": "; ".join("%s at %s" % (x["name"], where(level, goal[j])) for j, x in enumerate(items)) + ".",
            "marks": {"item": i, "spot": goal[i]}}


def board(level, work, marks):
    at = work["at"]
    used = {s: i for i, s in enumerate(at) if s is not None}
    items = [dict(x, id=i, at=at[i]) for i, x in enumerate(level["items"])]
    squares = [{"item": used.get(s), "feature": level["features"].get(str(s), "")} for s in range(level["rows"] * level["cols"])]
    clues = [{"text": plots.words(level, c), "state": plots.judge(level, c, at)} for c in level["clues"]]
    return {"rows": level["rows"], "cols": level["cols"], "people": level["people"], "items": items, "squares": squares, "clues": clues,
            "marks": marks}
