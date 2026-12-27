"""Remedy Book: combine what the keepers say to write down each brew. Rules module for shared/workshop_core.py; no DOM, no clock, no luck. Every
complaint, ingredient and brew is made up.

A board is {"pick": [number or null per slot], "tries": whole brews tasted so far}. The clue logic is brew.py."""

import brew
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "brew", "brews"
REWARD_TITLE, REWARD_TITLE_ONE = "Pages of the Remedy Book", "New page in the Remedy Book"
BEST_WORDS = "on the first tasting"
LEVELS = [level for chapter in CHAPTERS for level in chapter["levels"]]
EARLIER = {level["id"]: brew.recipe(level, level["answer"]) for level in LEVELS}
NAMES = {level["id"]: level["reward"] for level in LEVELS}

LABELS = {
    "first_solve": "First Page", "five_solves": "A Steady Ladle", "one_chapter": "A Chapter Written", "half_way": "Half the Book",
    "all_solved": "The Whole Remedy Book", "own_hands": "Listening Well", "second_opinion": "Second Opinion", "best_one": "Right First Time",
    "best_ten": "A Good Ear", "best_all": "The Healer's Equal", "every_chapter": "A Page from Every Season", "builds_on": "Old Pages, New Brews",
}
ABOUT = {
    "framing": "The healer Wenna is writing a Remedy Book for the town's small, odd troubles. Each keeper remembers a piece of each brew. Put the pieces "
               "together. Every complaint, herb and brew is invented: this is a story, not health advice.",
    "how": [
        "Read who is troubled and what each keeper remembers. Choose one thing for every part of the brew.",
        "When every part is chosen the brew is tasted, and each keeper's line shows whether it is kept.",
        "Every brew has exactly one answer that keeps every line. Later brews build on pages you may already have; the line repeats the old recipe.",
        "Each ingredient is warm or cool, and most have a taste. Those words are on its button.",
        "A best result is right on the first tasting. Clear starts the brew fresh.",
        "Keys: U undoes, C clears, N goes to the next brew, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every brew is proved to have exactly one answer.",
               "Every brew is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _builds(workshop):
    return sum(1 for i in workshop.solved_ids if any(c["c"][0] in ("like", "share") for c in workshop.by_id[i]["clues"]))


EXTRA = [("every_chapter", "Write a brew in every chapter.", 6, _visited), ("builds_on", "Write 5 brews that build on an earlier page.", 5, _builds)]


def start(level):
    return {"pick": [None] * len(level["slots"]), "tries": 0}


def _kept(level, clue, made):
    return brew.holds(clue["c"], made, EARLIER)


def solved(level, work):
    if None in work["pick"]:
        return False
    made = brew.recipe(level, work["pick"])
    return all(_kept(level, c, made) for c in level["clues"])


def move(level, work, request):
    do, s = request.get("do"), request.get("slot")
    if type(s) is not int or not 0 <= s < len(level["slots"]):
        return None, "There is no such part."
    slot, picks = level["slots"][s], list(work["pick"])
    if do == "drop":
        if picks[s] is None:
            return None, "Nothing is chosen there."
        picks[s] = None
        return {"pick": picks, "tries": work["tries"]}, "Taken out."
    i = request.get("item")
    if do != "pick" or type(i) is not int or not 0 <= i < len(slot["items"]):
        return None, "There is no such ingredient."
    if picks[s] == i:
        return None, "That is already in the brew."
    picks[s] = i
    tasted = None not in picks
    return {"pick": picks, "tries": work["tries"] + tasted}, "%s added.%s" % (slot["items"][i].capitalize(), " The brew is tasted." if tasted else "")


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"pick", "tries"} or not isinstance(data["pick"], list):
        return None
    picks, tries = data["pick"], data["tries"]
    if len(picks) != len(level["slots"]) or type(tries) is not int or not 0 <= tries <= 10 ** 6:
        return None
    if not all(i is None or (type(i) is int and 0 <= i < len(s["items"])) for i, s in zip(picks, level["slots"])):
        return None
    return {"pick": list(picks), "tries": tries}


def answer(level, work):
    new = list(level["answer"])
    return {"pick": new, "tries": max(1, work["tries"] + (work["pick"] != new))}


def score(level, work):
    return work["tries"]


def par(level):
    return 1


def score_words(level, work):
    return "Tasted %d time%s. Best is right on the first tasting." % (work["tries"], "" if work["tries"] == 1 else "s")


def status(level, work):
    picks = work["pick"]
    if solved(level, work):
        return "Every keeper nods. The brew is written down."
    if None in picks:
        return "%d of %d parts chosen." % (sum(i is not None for i in picks), len(picks))
    made = brew.recipe(level, picks)
    wrong = sum(not _kept(level, c, made) for c in level["clues"])
    return "The brew is tasted: %d line%s not kept." % (wrong, " is" if wrong == 1 else "s are")


def _strongest(level):
    """The clue that rules out the most brews on its own."""
    brews = [made for _, made in brew.every_brew(level)]
    return min(level["clues"], key=lambda c: sum(_kept(level, c, made) for made in brews))


def hint(level, work):
    goal, picks = level["answer"], work["pick"]
    wrong = [s for s in range(len(goal)) if picks[s] != goal[s]] or [0]
    s = wrong[0]
    slot = level["slots"][s]
    first = _strongest(level)
    return {"nudge": "Start with what %s says: %s" % (first["keeper"], brew.words(first["c"], EARLIER, NAMES)),
            "hint": "The %s is %s." % (brew.SLOT_NAMES[slot["key"]], slot["items"][goal[s]]),
            "answer": "The brew is %s." % brew.recipe_words(EARLIER[level["id"]]), "marks": {"slot": s, "item": goal[s]}}


def board(level, work, marks):
    picks = work["pick"]
    slots = [{"key": s["key"], "name": brew.SLOT_NAMES[s["key"]],
              "items": [{"name": n, "facts": ", ".join(brew.facts(n)), "picked": picks[k] == i} for i, n in enumerate(s["items"])]}
             for k, s in enumerate(level["slots"])]
    made = None if None in picks else brew.recipe(level, picks)
    clues = [{"keeper": c["keeper"], "words": brew.words(c["c"], EARLIER, NAMES),
              "state": "waiting" if made is None else "kept" if _kept(level, c, made) else "unkept"} for c in level["clues"]]
    book = [brew.recipe_words(EARLIER[lv["id"]]) for lv in LEVELS]          # the page shows only the pages already earned
    return {"case": level["case"], "slots": slots, "clues": clues, "tries": work["tries"], "book": book, "marks": marks}
