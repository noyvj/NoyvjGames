"""Candle Evening: light each candle in the one order the evening's customs allow. Rules module for shared/workshop_core.py; no DOM, no luck.

A board is {"lit": [places in the order they were lit]}. The customs and the search are customs.py."""

import customs
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "evening", "evenings"
REWARD_TITLE, REWARD_TITLE_ONE = "Evenings remembered", "An evening to remember"

LABELS = {
    "first_solve": "First Flame", "five_solves": "Keeper of Matches", "one_chapter": "A Season of Evenings", "half_way": "Half the Lamps",
    "all_solved": "Every Evening Kept", "own_hands": "By Heart", "second_opinion": "Second Opinion", "every_chapter": "All Four Gatherings",
    "round_table": "Round the Whole Table",
}
ABOUT = {
    "framing": "The town gathers at the shrine for small evenings of its own: a welcome, a first frost, a long journey. Each has customs about which "
               "candle is lit when. They belong to this made-up town and to nobody's religion.",
    "how": [
        "Tap a candle to light it next. Its number shows when it was lit.",
        "Tap a lit candle to put it out, along with every one lit after it.",
        "Each custom shows a tick when it is kept, a cross when it is broken and dots while it still waits.",
        "Exactly one order keeps every custom. The candles stand in places around the table; a gap in the ring means the two ends are not neighbours.",
        "Keys: arrows move round the candles, U undoes, C clears, N goes to the next evening, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed: the flames never burn down.", "Nothing is lost: undo and clear are free.", "No luck: every evening has exactly one order.",
               "Every evening is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _round(workshop):
    return sum(1 for i in workshop.solved_ids if workshop.by_id[i]["ring"])


EXTRA = [("every_chapter", "Keep an evening in every chapter.", 4, _visited), ("round_table", "Keep 5 evenings around a closed ring.", 5, _round)]


def start(level):
    return {"lit": []}


def solved(level, work):
    return customs.all_kept(level, work["lit"])


def move(level, work, request):
    lit, do, i = list(work["lit"]), request.get("do"), request.get("candle")
    if type(i) is not int or not 0 <= i < len(level["candles"]) or do not in ("light", "snuff"):
        return None, "There is no such candle."
    name = level["candles"][i]["name"]
    if do == "snuff":
        if i not in lit:
            return None, "That candle is not lit."
        return {"lit": lit[:lit.index(i)]}, "Put out the %s candle and any lit after it." % name
    if i in lit:
        return None, "That candle is already burning."
    lit.append(i)
    broken = [r for r in level["rules"] if customs.judge(level, r, lit) == "broken"]
    text = "The %s candle is lit." % name
    return {"lit": lit}, text + (" A custom is broken." if broken else "")


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"lit"} or not isinstance(data["lit"], list):
        return None
    lit = data["lit"]
    if any(type(p) is not int or not 0 <= p < len(level["candles"]) for p in lit) or len(set(lit)) != len(lit):
        return None
    return {"lit": list(lit)}


def answer(level, work):
    return {"lit": list(level["answer"])}


def status(level, work):
    if solved(level, work):
        return "Every custom is kept. The evening goes gently."
    broken = sum(customs.judge(level, r, work["lit"]) == "broken" for r in level["rules"])
    text = "%d of %d candles lit." % (len(work["lit"]), len(level["candles"]))
    return text + (" %d custom%s broken." % (broken, "" if broken == 1 else "s") if broken else "")


def hint(level, work):
    goal, lit, candles = level["answer"], work["lit"], level["candles"]
    same = 0
    while same < len(lit) and lit[same] == goal[same]:
        same += 1
    pins = [r for r in level["rules"] if r["t"] in ("first", "last", "nth", "next")]
    nudge = ("Start with the custom that pins the most down: " + customs.words(level, pins[0])) if pins else \
        "Ask which candles cannot be first: anything that has to follow another is out."
    step = goal[min(same, len(goal) - 1)]
    lead = "Your first %s right. " % ("candle is" if same == 1 else "%d are" % same) if same else "Nothing to keep yet. "
    if same < len(lit):
        lead += "Put out the %s candle and those after it. " % candles[lit[same]]["name"]
    return {"nudge": nudge, "hint": lead + "Candle number %d in the evening is the %s one." % (same + 1, candles[step]["name"]),
            "answer": "In order: %s." % ", ".join(candles[p]["name"] for p in goal), "marks": {"candle": step}}


def board(level, work, marks):
    lit = work["lit"]
    candles = [{"id": i, "name": c["name"], "height": c["height"], "size": customs.HEIGHTS[c["height"]],
                "lit": lit.index(i) + 1 if i in lit else 0} for i, c in enumerate(level["candles"])]
    rules = [{"text": customs.words(level, r), "state": customs.judge(level, r, lit)} for r in level["rules"]]
    return {"candles": candles, "ring": level["ring"], "rules": rules, "marks": marks}
