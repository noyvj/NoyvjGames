"""Grain Reading: look at the face of an offcut and work out which tool made it and how the saw met the log. The rules module
shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"set": [tool, angle, offset], "cuts": [[tool, angle, offset], ...]}: the dials, and every cut made on this level."""

import grain
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "offcut", "offcuts"
REWARD_TITLE, REWARD_TITLE_ONE = "Sawn boards", "New board"
BEST_WORDS = "on the first cut"
DIALS = ("tool", "angle", "offset")
NAMES = {"tool": {k: v[0] for k, v in grain.TOOLS.items()}, "angle": grain.ANGLES, "offset": grain.OFFSETS}
KEPT = 20

LABELS = {
    "first_solve": "First Reading", "five_solves": "Keen Eye", "one_chapter": "A Whole Shelf", "half_way": "Halfway through the Stack",
    "all_solved": "Grain Master", "own_hands": "By the Rings", "second_opinion": "Second Opinion", "best_one": "First Cut",
    "best_ten": "Ten True Cuts", "best_all": "Never a Wasted Board",
}
ABOUT = {
    "framing": "The woodcutter hands you offcuts and asks how each one was made. Read the rings and the tool marks, set the saw the same way and "
               "cut a matching board. The woodcutter is invented; the ring shapes are true to the geometry of a gently tapering log.",
    "how": [
        "Look at the offcut: the shape of its rings tells the angle and where the saw ran, and the marks tell the tool.",
        "Set the dials, then make the cut. Your board appears beside the offcut to compare.",
        "Straight across a log gives circles (wherever the saw runs); a slant stretches them into ovals; cutting along gives lines, or arches to one side of the heart.",
        "Turned offcuts in the last shelf lie sideways or upside down. Your board is turned the same way.",
        "Keys: C clears, U undoes, N goes to the next offcut, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: wrong cuts only mean another board, and clear starts afresh.",
               "No luck: every offcut matches exactly one setting.", "Every offcut is open from the start."],
}


def options(level, dial):
    return level[dial + "s"]


def start(level):
    return {"set": list(level["start"]), "cuts": []}


def solved(level, work):
    return bool(work["cuts"]) and work["cuts"][-1] == level["target"]


def score(level, work):
    return len(work["cuts"])


def par(level):
    return 1


def score_words(level, work):
    n = len(work["cuts"])
    if not n:
        return "The best reading is right on the first cut."
    return "%d cut%s made here. The best reading is right on the first cut." % (n, "" if n == 1 else "s")


def move(level, work, request):
    what = request.get("do")
    if what == "set":
        dial, value = request.get("dial"), request.get("value")
        if dial not in DIALS or not isinstance(value, str) or value not in options(level, dial):
            return None, "There is no such setting."
        k = DIALS.index(dial)
        if work["set"][k] == value:
            return None, "The dial is already there."
        setting = list(work["set"])
        setting[k] = value
        return {"set": setting, "cuts": [list(c) for c in work["cuts"]]}, "%s set." % NAMES[dial][value]
    if what == "cut":
        if work["cuts"] and work["cuts"][-1] == work["set"]:
            return None, "You have just made that cut. Change a dial first."
        cuts = [list(c) for c in work["cuts"]] + [list(work["set"])]
        new = {"set": list(work["set"]), "cuts": cuts[-KEPT:]}
        return new, "The board matches." if solved(level, new) else "Cut. It does not match yet."
    return None, "There is no such move."


def _setting(level, value):
    return (isinstance(value, list) and len(value) == 3
            and all(isinstance(v, str) and v in options(level, d) for d, v in zip(DIALS, value)))


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"set", "cuts"} or not _setting(level, data["set"]):
        return None
    cuts = data["cuts"]
    if not isinstance(cuts, list) or len(cuts) > KEPT or not all(_setting(level, c) for c in cuts):
        return None
    return {"set": list(data["set"]), "cuts": [list(c) for c in cuts]}


def matches(level):
    """Every setting whose face is exactly the offcut's: the solver's proof that there is one answer."""
    wanted = grain.face(level["wood"], *level["target"])
    return [[t, a, o] for t in level["tools"] for a in level["angles"] for o in level["offsets"]
            if grain.face(level["wood"], t, a, o) == wanted]


def answer(level, work):
    target = list(level["target"])
    cuts = [list(c) for c in work["cuts"]]
    if not cuts or cuts[-1] != target:
        cuts = (cuts + [target])[-KEPT:]
    return {"set": target, "cuts": cuts}


def hint(level, work):
    tool, angle, offset = level["target"]
    where = ", " + grain.OFFSETS[offset].lower() if len(level["offsets"]) > 1 else ""
    second = "The saw ran %s%s." % (grain.ANGLES[angle].lower(), where)
    return {"nudge": "Read the ring shape first, then the marks. Are the rings closed, stretched, running off, or straight?",
            "hint": second,
            "answer": "Set %s, %s, %s, then make the cut." % (grain.TOOLS[tool][0], grain.ANGLES[angle], grain.OFFSETS[offset].lower()),
            "marks": {"angle": angle, "offset": offset}}


def status(level, work):
    n = len(work["cuts"])
    if solved(level, work):
        return "Your board matches the offcut."
    if not n:
        return "Set the dials and make a cut."
    return "Not the same yet. %d cut%s made." % (n, "" if n == 1 else "s")


def _view(level, setting):
    shown = grain.face(level["wood"], *setting)
    shown["words"] = grain.words(*setting)
    return shown


def board(level, work, marks):
    dials = [{"id": d, "name": {"tool": "Tool", "angle": "Angle of the saw", "offset": "Where it ran"}[d],
              "options": [{"id": v, "label": NAMES[d][v]} for v in options(level, d)], "value": work["set"][k]}
             for k, d in enumerate(DIALS) if len(options(level, d)) > 1]
    fixed = ["%s: %s" % ({"tool": "Tool", "angle": "Angle", "offset": "Run"}[d], NAMES[d][options(level, d)[0]].lower())
             for d in DIALS if len(options(level, d)) == 1]
    return {"turn": level["turn"], "target": _view(level, level["target"]),
            "last": _view(level, work["cuts"][-1]) if work["cuts"] else None, "dials": dials, "fixed": fixed, "marks": marks}
