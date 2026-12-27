"""Shelf Labels: work out which herb is in which jar. Rules module for shared/workshop_core.py; no DOM, no clock, no luck. Every herb is made up.

A board is {"labels": [herb index or null, one per jar]}. The clue logic is deduce.py."""

import deduce
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "shelf", "shelves"
REWARD_TITLE, REWARD_TITLE_ONE = "Labelled shelves", "New labelled shelf"

LABELS = {
    "first_solve": "First Label", "five_solves": "Neat Hand", "one_chapter": "A Whole Cupboard", "half_way": "Half the Pantry",
    "all_solved": "Keeper of Jars", "own_hands": "Sharp Nose", "second_opinion": "Second Opinion",
    "every_chapter": "Every Cupboard Opened", "two_chapters": "Two Cupboards Done",
}
ABOUT = {
    "framing": "The labels have fallen off every jar in the healer's cupboard. Wenna's notes and what you can see and smell are enough to put them back. "
               "The herbs and their uses are invented, and nothing here is health advice.",
    "how": [
        "Tap a herb in the list, then tap a jar. Tap a labelled jar to take the label off, or choose another herb and tap over it to swap.",
        "Each jar shows its colour and smell in words. Jars are numbered from the left, so a lower number is further left.",
        "The herbal list says what each herb is used for. Some notes name a herb only by its use.",
        "A mark beside each note shows whether it is kept, broken, or still open.",
        "Every shelf has exactly one labelling that keeps every note.",
        "Keys: arrows move along the jars, U undoes, C clears, N goes to the next shelf, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every shelf is proved to have exactly one answer.",
               "Every shelf is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full_chapters(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Label a shelf in every chapter.", 4, _visited), ("two_chapters", "Finish every shelf in two chapters.", 2, _full_chapters)]


def start(level):
    return {"labels": [None] * len(level["jars"])}


def solved(level, work):
    labels = work["labels"]
    return None not in labels and all(deduce.holds(level, labels, c) for c in level["clues"])


def _herb(level, i):
    return level["herbs"][i]["name"]


def move(level, work, request):
    count = len(level["jars"])
    labels, do, jar = list(work["labels"]), request.get("do"), request.get("jar")
    if type(jar) is not int or not 0 <= jar < count:
        return None, "There is no such jar."
    if do == "lift":
        if labels[jar] is None:
            return None, "That jar has no label."
        labels[jar] = None
        return {"labels": labels}, "Label taken off."
    if do != "put":
        return None, "There is no such move."
    i = request.get("name")
    if type(i) is not int or not 0 <= i < count:
        return None, "There is no such herb."
    if labels[jar] == i:
        return None, "That jar already says so."
    if i in labels:
        labels[labels.index(i)] = labels[jar]
    labels[jar] = i
    return {"labels": labels}, "Jar %d labelled %s." % (jar + 1, _herb(level, i))


def clean(level, data):
    count = len(level["jars"])
    if not isinstance(data, dict) or set(data) != {"labels"} or not isinstance(data["labels"], list) or len(data["labels"]) != count:
        return None
    labels = data["labels"]
    if not all(v is None or (type(v) is int and 0 <= v < count) for v in labels):
        return None
    used = [v for v in labels if v is not None]
    return {"labels": list(labels)} if len(used) == len(set(used)) else None


def answer(level, work):
    return {"labels": list(level["home"])}


def status(level, work):
    labels = work["labels"]
    if solved(level, work):
        return "Every note is kept. The shelf is labelled."
    broken = sum(deduce.holds(level, labels, c) is False for c in level["clues"])
    return "%d of %d jars labelled. %s" % (sum(v is not None for v in labels), len(labels),
                                           "No note is broken." if not broken else "%d note%s broken." % (broken, " is" if broken == 1 else "s are"))


def hint(level, work):
    goal, labels = level["home"], work["labels"]
    wrong = [j for j in range(len(goal)) if labels[j] is not None and labels[j] != goal[j]]
    if wrong:
        jar, nudge = wrong[0], "Jar %d has the wrong label." % (wrong[0] + 1)
    else:
        empty = [j for j in range(len(goal)) if labels[j] is None] or [0]
        named = {c[1][1] for c in level["clues"] if c[0] in ("colour", "smell")}
        jar = next((j for j in empty if goal[j] in named), empty[0])
        note = next((c for c in level["clues"] if goal[jar] in [r[1] for r in c[1:] if isinstance(r, list)]), level["clues"][0])
        nudge = "Read this note again: %s" % deduce.words(level, note)
    return {"nudge": nudge, "hint": "Jar %d holds %s." % (jar + 1, _herb(level, goal[jar])),
            "answer": "From the left: %s." % ", ".join(_herb(level, i) for i in goal), "marks": {"jar": jar, "name": goal[jar]}}


def board(level, work, marks):
    labels = work["labels"]
    jars = [dict(jar, label=labels[j]) for j, jar in enumerate(level["jars"])]
    herbs = [dict(herb, jar=labels.index(i) if i in labels else None) for i, herb in enumerate(level["herbs"])]
    states = {True: "kept", False: "broken", None: "open"}
    notes = [{"words": deduce.words(level, c), "state": states[deduce.holds(level, labels, c)]} for c in level["clues"]]
    return {"jars": jars, "herbs": herbs, "notes": notes, "marks": marks}
