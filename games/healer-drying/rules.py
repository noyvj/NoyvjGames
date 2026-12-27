"""Drying Loft: hang every herb where it gets the light and air it needs. Rules module for shared/workshop_core.py; no DOM, no clock, no luck.

A board is {"at": [hook or null, one per herb]}. The light, air and search logic is loft.py."""

import levels
import loft

CHAPTERS = levels.CHAPTERS
THING, THINGS = "loft", "lofts"
REWARD_TITLE, REWARD_TITLE_ONE = "Dried bundles", "New dried bundle"

LABELS = {
    "first_solve": "First Bundle Hung", "five_solves": "Rafters Filling", "one_chapter": "One Whole Season", "half_way": "Halfway to Winter",
    "all_solved": "Loft Keeper", "own_hands": "My Own Racks", "second_opinion": "Second Opinion", "every_chapter": "Every Season",
    "shade_lover": "Friend of the Shade",
}
ABOUT = {
    "framing": "The healer's loft is bare and the cold is coming. Hang each bundle where the window and the floor vent give it what it likes. "
               "Every herb here is invented; nothing is advice about real plants.",
    "how": [
        "Tap a herb in the basket, then tap an empty hook. Tap a hung herb to take it down.",
        "Light comes through the window on the left. Every bundle between a hook and the window shades it by the shade it casts.",
        "Air rises from the vent in the floor. Every bundle hung below a hook takes away the air it blocks.",
        "Each empty hook shows the light and air it would get right now. A herb is content when its light is inside its range and its air is enough.",
        "Some herbs smell strong and may not hang next to another strong one, above, below or to either side. A beam hook cannot be used.",
        "Keys: arrows move across the hooks, U undoes, C clears, N goes to the next loft, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every loft is proved to have a content arrangement.",
               "Every loft is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _shade(workshop):
    return sum(1 for i in workshop.solved_ids if any(h["light"][1] <= 1 for h in workshop.by_id[i]["herbs"]))


EXTRA = [("every_chapter", "Fill a loft in every season.", 4, _visited), ("shade_lover", "Fill 8 lofts that hold a shade-loving herb.", 8, _shade)]


def start(level):
    return {"at": [None] * len(level["herbs"])}


def solved(level, work):
    return loft.content(level, work["at"])


def move(level, work, request):
    herbs = level["herbs"]
    at, do, i = list(work["at"]), request.get("do"), request.get("item")
    if type(i) is not int or not 0 <= i < len(herbs):
        return None, "There is no such herb."
    name = herbs[i]["name"]
    if do == "lift":
        if at[i] is None:
            return None, "That is still in the basket."
        at[i] = None
        return {"at": at}, "%s is back in the basket." % name.capitalize()
    spot = request.get("spot")
    if do != "place" or type(spot) is not int or not 0 <= spot < level["rows"] * level["cols"]:
        return None, "There is no such move."
    if spot in level.get("beam", []):
        return None, "That is a beam: nothing hangs there."
    if at[i] == spot:
        return None, "It is already there."
    if spot in at:
        return None, "Something already hangs on that hook."
    at[i] = spot
    wrong = loft.troubles(level, at, i)
    return {"at": at}, "%s hung: it %s." % (name.capitalize(), " and ".join(wrong)) if wrong else "%s hung, and content." % name.capitalize()


def clean(level, data):
    count, size = len(level["herbs"]), level["rows"] * level["cols"]
    if not isinstance(data, dict) or set(data) != {"at"} or not isinstance(data["at"], list) or len(data["at"]) != count:
        return None
    used = [s for s in data["at"] if s is not None]
    if any(type(s) is not int or not 0 <= s < size or s in level.get("beam", []) for s in used) or len(set(used)) != len(used):
        return None
    return {"at": list(data["at"])}


def _goal(level, at):
    """The content loft that keeps the most bundles where they hang: there can be more than one, and the stored one is preferred."""
    goal = level["answer"]
    if all(s is None or s == goal[i] for i, s in enumerate(at)):
        return goal
    every = loft.solutions(level, cap=200) or [goal]
    return max(every, key=lambda g: (sum(s == g[i] for i, s in enumerate(at)), g == goal))


def answer(level, work):
    return {"at": list(_goal(level, work["at"]))}


def where(level, spot):
    r, c = divmod(spot, level["cols"])
    return "row %d, column %d" % (r + 1, c + 1)


def wants(herb):
    lo, hi = herb["light"]
    text = "light %d" % lo if lo == hi else "light %d to %d" % (lo, hi)
    text += ", air %d or more" % herb["air"] if herb["air"] else ""
    return text


def status(level, work):
    at = work["at"]
    if solved(level, work):
        return "Every bundle is content. The loft smells wonderful."
    hung = sum(s is not None for s in at)
    happy = sum(1 for i, s in enumerate(at) if s is not None and not loft.troubles(level, at, i))
    return "%d of %d hung. %d content." % (hung, len(at), happy)


def hint(level, work):
    at, herbs = work["at"], level["herbs"]
    goal = _goal(level, at)
    wrong = [i for i in range(len(herbs)) if at[i] != goal[i]] or [0]
    i = max(wrong, key=lambda j: (herbs[j]["shade"] + herbs[j]["bulk"], herbs[j]["air"]))
    picky = min(range(len(herbs)), key=lambda j: (herbs[j]["light"][1] - herbs[j]["light"][0], -herbs[j]["air"], j))
    return {"nudge": "Start at the window side: a herb there shades everything behind it. %s is particular (%s)." %
                     (herbs[picky]["name"].capitalize(), wants(herbs[picky])),
            "hint": "In one content loft, %s hangs at %s." % (herbs[i]["name"], where(level, goal[i])),
            "answer": "; ".join("%s at %s" % (h["name"], where(level, goal[j])) for j, h in enumerate(herbs)) + ".",
            "marks": {"item": i, "spot": goal[i]}}


def board(level, work, marks):
    at = work["at"]
    used = loft.taken(at)
    herbs = []
    for i, h in enumerate(level["herbs"]):
        hung = at[i] is not None
        herbs.append({"id": i, "name": h["name"], "shade": h["shade"], "bulk": h["bulk"], "wants": wants(h), "strong": bool(h.get("strong")),
                      "at": at[i], "troubles": loft.troubles(level, at, i),
                      "light": loft.light(level, at, at[i]) if hung else None, "air": loft.air(level, at, at[i]) if hung else None})
    cells = [{"herb": used.get(s), "beam": s in level.get("beam", []), "light": loft.light(level, at, s), "air": loft.air(level, at, s)}
             for s in range(level["rows"] * level["cols"])]
    return {"rows": level["rows"], "cols": level["cols"], "window": level["window"], "vent": level["vent"], "herbs": herbs, "cells": cells,
            "marks": marks}
