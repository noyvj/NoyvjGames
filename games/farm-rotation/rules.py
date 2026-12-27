"""Bed Turns: plan which crop goes in which bed, season by season, so the order is filled and the soil recovers. The rules module
shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"plots": [[crop or "" for each bed] for each season]}. The crops and the planner are crops.py."""

import crops
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "plan", "plans"
REWARD_TITLE, REWARD_TITLE_ONE = "Harvest boxes", "Box packed"
BEST_WORDS = "with the richest soil"

LABELS = {
    "first_solve": "First Sowing", "five_solves": "Field Hand", "one_chapter": "A Whole Field", "half_way": "Halfway Through the Year",
    "all_solved": "Keeper of the Beds", "own_hands": "Your Own Almanac", "second_opinion": "Second Opinion", "best_one": "Black Earth",
    "best_ten": "Ten Rich Fields", "best_all": "The Richest Farm",
}
ABOUT = {
    "framing": "The settlement wants food now and soil next year. Some crops feed hard and some give back. The farm is invented.",
    "how": [
        "Pick a crop, then tap a season square for a bed. Tap the same crop again to pull it out.",
        "Each crop changes the soil. A bed cannot drop below 0 and never holds more than 5.",
        "A bed cannot grow the same family two seasons running, counting what grew there last year.",
        "Fill the order, and leave each bed with at least the soil it asks for. Every square gets a crop; clover rests a bed.",
        "Keys: arrows move, Enter acts, 1 to 5 pick a crop, U undoes, C clears, N next, H suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing dies: a plan that breaks a rule is only marked until you change it.",
               "No luck: every plan has a checked answer.", "Every plan is open from the start."],
}


def _fixed(level):
    return {(s, b): c for s, b, c in level["fixed"]}


def _filled(work):
    return {(s, b): c for s, row in enumerate(work["plots"]) for b, c in enumerate(row) if c}


def start(level):
    held = _fixed(level)
    return {"plots": [[held.get((s, b), "") for b in range(level["beds"])] for s in range(level["seasons"])]}


def _walk(level, work, bed):
    """(soil after each season or None once a gap is met, fault words per season)."""
    soil, faults = level["start"][bed], []
    last = level["last"][bed]
    family, after = crops.CROPS[last][1] if last else "", []
    for s in range(level["seasons"]):
        crop = work["plots"][s][bed]
        fault = ""
        if not crop:
            soil, family = None, ""
        else:
            if crops.CROPS[crop][1] == family:
                fault = "same family twice"
            elif crops.banned(level, bed, s, crop):
                fault = "cannot grow here now"
            if soil is not None:
                if soil + crops.CROPS[crop][2] < 0:
                    fault = fault or "soil worn out"
                soil = crops.step(soil, crop)
            family = crops.CROPS[crop][1]
        after.append(soil)
        faults.append(fault)
    return after, faults


def _harvest(level, work):
    grown = [c for row in work["plots"] for c in row]
    return {c: grown.count(c) for c in level["need"]}


def solved(level, work):
    if any(not c for row in work["plots"] for c in row):
        return False
    have = _harvest(level, work)
    if any(have[c] < n for c, n in level["need"].items()):
        return False
    for bed in range(level["beds"]):
        after, faults = _walk(level, work, bed)
        if any(faults) or after[-1] < level["target"][bed]:
            return False
    return True


def _total(level, work):
    return sum(_walk(level, work, bed)[0][-1] or 0 for bed in range(level["beds"]))


def score(level, work):
    return -_total(level, work)


def par(level):
    return -level["best"]


def score_words(level, work):
    if any(not c for row in work["plots"] for c in row):
        return "The richest plan leaves %d soil across the beds." % level["best"]
    return "Soil left across the beds: %d. The richest plan leaves %d." % (_total(level, work), level["best"])


def move(level, work, request):
    what, bed, season = request.get("do"), request.get("bed"), request.get("season")
    if what not in ("plant", "pull") or type(bed) is not int or type(season) is not int or not (0 <= bed < level["beds"] and 0 <= season < level["seasons"]):
        return None, "There is no such move."
    if (season, bed) in _fixed(level):
        return None, "That was sown already. It stays."
    plots = [list(row) for row in work["plots"]]
    if what == "pull":
        if not plots[season][bed]:
            return None, "That square is empty."
        plots[season][bed] = ""
        return {"plots": plots}, "Pulled up."
    crop = request.get("crop")
    if not isinstance(crop, str) or crop not in level["crops"]:
        return None, "There is no such crop here."
    if plots[season][bed] == crop:
        plots[season][bed] = ""
        return {"plots": plots}, "Pulled up."
    plots[season][bed] = crop
    return {"plots": plots}, "Sown: %s." % crops.CROPS[crop][0]


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"plots"} or not isinstance(data["plots"], list) or len(data["plots"]) != level["seasons"]:
        return None
    allowed = [""] + list(level["crops"])
    for row in data["plots"]:
        if not isinstance(row, list) or len(row) != level["beds"] or any(not isinstance(c, str) or c not in allowed for c in row):
            return None
    if any(data["plots"][s][b] != c for (s, b), c in _fixed(level).items()):
        return None
    return {"plots": [list(row) for row in data["plots"]]}


def answer(level, work):
    return {"plots": [list(row) for row in level["solution"]]}


def _at(season, bed):
    return "season %d of bed %d" % (season + 1, bed + 1)


def hint(level, work):
    good = answer(level, work)["plots"]
    held, filled = _fixed(level), _filled(work)
    whole = "A richest plan: %s." % "; ".join("bed %d grows %s" % (b + 1, ", ".join(crops.CROPS[good[s][b]][0] for s in range(level["seasons"])))
                                             for b in range(level["beds"]))
    found = crops.best(level, filled)
    if found is None or found[0] < level["best"]:
        wrong = sorted(p for p, c in filled.items() if p not in held and good[p[0]][p[1]] != c)
        season, bed = wrong[-1]
        return {"nudge": "One of your squares stands in the way of the richest plan.", "hint": "Pull up %s." % _at(season, bed), "answer": whole,
                "marks": {"cells": [[season, bed]]}}
    for season in range(level["seasons"]):
        for bed in range(level["beds"]):
            if (season, bed) not in filled:
                return {"nudge": "Look at %s." % _at(season, bed), "hint": "%s goes there." % crops.CROPS[found[1][bed][season]][0], "answer": whole,
                        "marks": {"cells": [[season, bed]]}}
    return {"nudge": "The plan is complete.", "hint": "Nothing more is needed.", "answer": whole, "marks": {}}


def status(level, work):
    if solved(level, work):
        return "The order is filled and the soil holds."
    have = _harvest(level, work)
    order = ", ".join("%s %d of %d" % (crops.CROPS[c][0], min(have[c], n), n) for c, n in level["need"].items())
    faults = sum(1 for bed in range(level["beds"]) for f in _walk(level, work, bed)[1] if f)
    ends = [(_walk(level, work, bed)[0][-1], level["target"][bed]) for bed in range(level["beds"])]
    low = sum(1 for end, target in ends if end is not None and end < target)
    words = "Order: %s." % order
    if faults:
        words += " %d square%s breaks a rule." % (faults, "" if faults == 1 else "s")
    if low:
        words += " %d bed%s ends with too little soil." % (low, "" if low == 1 else "s")
    return words


def board(level, work, marks):
    held, have = _fixed(level), _harvest(level, work)
    walks = [_walk(level, work, bed) for bed in range(level["beds"])]
    cells = [[{"crop": work["plots"][s][b], "soil": walks[b][0][s], "fixed": (s, b) in held, "fault": walks[b][1][s]}
              for b in range(level["beds"])] for s in range(level["seasons"])]
    tray = [{"id": c, "name": crops.CROPS[c][0], "family": crops.CROPS[c][1], "change": crops.CROPS[c][2], "need": level["need"].get(c, 0),
             "have": have.get(c, 0)} for c in level["crops"]]
    beds = [{"start": level["start"][b], "last": crops.CROPS[level["last"][b]][0] if level["last"][b] else "", "target": level["target"][b],
             "end": walks[b][0][-1]} for b in range(level["beds"])]
    bans = ["Bed %d cannot grow %s%s." % (b + 1, crops.CROPS[c][0], "" if s < 0 else " in season %d" % (s + 1)) for b, s, c in level["bans"]]
    return {"seasons": level["seasons"], "cols": level["beds"], "cells": cells, "crops": tray, "beds": beds, "bans": bans,
            "done": solved(level, work), "marks": marks}
