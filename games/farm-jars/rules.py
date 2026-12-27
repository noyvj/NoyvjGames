"""Pantry Shelves: stand every jar on the shelves so each can be reached when its week comes. The rules module shared/workshop_core.py drives; no DOM,
no clock, no luck.

A board is {"at": [[shelf, depth, column] or null for each jar]}. Fitting, reaching and the solver are jars.py."""

import jars
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "larder", "larders"
REWARD_TITLE, REWARD_TITLE_ONE = "Preserves", "On the shelf"

LABELS = {
    "first_solve": "First Jar", "five_solves": "Jam Maker", "one_chapter": "A Whole Cupboard", "half_way": "Halfway Stocked",
    "all_solved": "Master of the Larder", "own_hands": "Your Own Shelving", "second_opinion": "Second Opinion",
    "every_shelf": "A Bit of Everything", "deep_shelves": "Three Deep",
}
ABOUT = {
    "framing": "The harvest is in jars and the pantry is small. Shelve them so that, week by week, the one you want can be reached. The pantry is invented.",
    "how": [
        "Pick a jar, then tap a space on a shelf. The bottom row of each shelf is the front. Tap a jar on the shelf, with none chosen, to take it down.",
        "A jar must fit under its shelf, and a wide crock takes two spaces side by side.",
        "Each jar says the week it is wanted. You can reach over a shorter jar, and a jar wanted no later will be gone by then.",
        "So a jar is stuck when something in front of it is as tall or taller and wanted later.",
        "Keys: arrows move, Enter acts, 1 to 9 pick a jar, U undoes, C clears, N next, H suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing spoils while you think.", "No luck: every larder has a checked answer.", "Every larder is open from the start."],
}


def _chapter_counts(workshop):
    return [sum(1 for level in c["levels"] if level["id"] in workshop.solved_ids) for c in workshop.chapters]


EXTRA = [
    ("every_shelf", "Solve a larder from every chapter.", 4, lambda w: sum(1 for n in _chapter_counts(w) if n)),
    ("deep_shelves", "Solve 3 larders from the last chapter.", 3, lambda w: _chapter_counts(w)[-1]),
]


def _placed(work):
    return {i: p for i, p in enumerate(work["at"]) if p is not None}


def _stuck(level, at):
    return sorted({back for back, pb in at.items() for front, pf in at.items() if front != back and jars.blocks(level, front, pf, back, pb)})


def start(level):
    return {"at": [None] * len(level["jars"])}


def solved(level, work):
    at = _placed(work)
    return len(at) == len(level["jars"]) and not _stuck(level, at)


def _holder(level, at, square):
    return next((i for i, p in at.items() if square in jars.squares(level, i, p)), None)


def move(level, work, request):
    what, s, d, c = request.get("do"), request.get("s"), request.get("d"), request.get("c")
    if what not in ("place", "lift") or not all(type(v) is int for v in (s, d, c)):
        return None, "There is no such move."
    if not (0 <= s < len(level["shelves"]) and 0 <= d < level["shelves"][s]["d"] and 0 <= c < level["shelves"][s]["w"]):
        return None, "There is no such space."
    at = _placed(work)
    new = [list(p) if p else None for p in work["at"]]
    if what == "lift":
        jar = _holder(level, at, (s, d, c))
        if jar is None:
            return None, "That space is empty."
        new[jar] = None
        return {"at": new}, "%s taken down." % level["jars"][jar]["name"]
    jar = request.get("jar")
    if type(jar) is not int or not 0 <= jar < len(level["jars"]):
        return None, "There is no such jar."
    info = level["jars"][jar]
    if info["h"] > level["shelves"][s]["h"]:
        return None, "%s is too tall for that shelf." % info["name"]
    c = min(c, level["shelves"][s]["w"] - info["w"])                 # a wide crock tapped at the end slides back in
    if new[jar] == [s, d, c]:
        return None, "%s is there already." % info["name"]
    others = {i: p for i, p in at.items() if i != jar}
    if any(_holder(level, others, square) is not None for square in jars.squares(level, jar, [s, d, c])):
        return None, "That space is taken."
    new[jar] = [s, d, c]
    return {"at": new}, "%s shelved." % info["name"]


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"at"} or not isinstance(data["at"], list) or len(data["at"]) != len(level["jars"]):
        return None
    taken = set()
    for jar, p in enumerate(data["at"]):
        if p is None:
            continue
        if not isinstance(p, list) or len(p) != 3 or not all(type(v) is int for v in p) or not jars.stands(level, jar, p):
            return None
        here = set(jars.squares(level, jar, p))
        if here & taken:
            return None
        taken |= here
    return {"at": [list(p) if p else None for p in data["at"]]}


def answer(level, work):
    return {"at": [list(p) for p in level["solution"]]}


def _where(level, place):
    s, d, c = place
    depth = level["shelves"][s]["d"]
    row = "front" if d == 0 else "back" if d == depth - 1 else "middle"
    return "shelf %d, %s row, space %d" % (s + 1, row, c + 1)


def hint(level, work):
    at, names = _placed(work), [j["name"] for j in level["jars"]]
    good = {i: list(p) for i, p in enumerate(level["solution"])}
    whole = "One way: %s." % "; ".join("%s on %s" % (names[i], _where(level, p)) for i, p in sorted(good.items()))
    wrong = [i for i, p in at.items() if p != good[i]]
    plan = jars.solve(level, at) if wrong else level["solution"]     # nothing astray: the checked shelving carries on
    if plan is None:
        jar = wrong[-1]
        return {"nudge": "The rest will not fit round one of your jars.", "hint": "Take %s down." % names[jar], "answer": whole,
                "marks": {"squares": [list(q) for q in jars.squares(level, jar, at[jar])]}}
    waiting = [i for i in range(len(names)) if i not in at]
    if not waiting:
        return {"nudge": "Every jar is within reach.", "hint": "Nothing more is needed.", "answer": whole, "marks": {}}
    jar = max(waiting, key=lambda i: (level["jars"][i]["w"], level["jars"][i]["h"], level["jars"][i]["week"], -i))
    return {"nudge": "Find a home for %s next." % names[jar], "hint": "Stand it on %s." % _where(level, plan[jar]), "answer": whole,
            "marks": {"squares": [list(q) for q in jars.squares(level, jar, plan[jar])], "jar": jar}}


def status(level, work):
    at = _placed(work)
    stuck = _stuck(level, at)
    if solved(level, work):
        return "Every jar can be reached in its week."
    words = "%d of %d jars shelved." % (len(at), len(level["jars"]))
    return words + (" Stuck behind another: %s." % ", ".join(level["jars"][i]["name"] for i in stuck) if stuck else "")


def board(level, work, marks):
    at = _placed(work)
    stuck = _stuck(level, at)
    shelves = []
    for s, shelf in enumerate(level["shelves"]):
        rows = []
        for d in range(shelf["d"]):
            row = []
            for c in range(shelf["w"]):
                jar = _holder(level, at, (s, d, c))
                row.append(None if jar is None else {"jar": jar, "first": at[jar][2] == c})
            rows.append(row)
        shelves.append({"h": shelf["h"], "w": shelf["w"], "d": shelf["d"], "rows": rows})
    tray = [dict(j, placed=i in at, stuck=i in stuck) for i, j in enumerate(level["jars"])]
    return {"shelves": shelves, "jars": tray, "done": solved(level, work), "marks": marks}
