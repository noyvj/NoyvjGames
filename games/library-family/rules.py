"""Family Tree: fill a family's tree from scattered records; a finished tree opens that family's quest. The rules module
shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"slots": [name index or null, one per place in the tree]}. Kinship is kin.py."""

import kin
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "family", "families"
REWARD_TITLE, REWARD_TITLE_ONE = "Family quests", "New family quest"
SOURCES = ("Parish book", "Old letter", "Gravestone", "Tax roll", "Song sheet", "Pedlar's receipt", "Recipe margin")

LABELS = {
    "first_solve": "First Branch", "five_solves": "Five Hearths", "one_chapter": "A Whole Grove", "half_way": "Half the Forest's Names",
    "all_solved": "Every Name Remembered", "own_hands": "Long Memory", "second_opinion": "Second Opinion",
    "every_chapter": "Old and Young", "two_chapters": "Two Groves",
}
ABOUT = {
    "framing": "The records of the families who once lived around the cabin are scattered: a line in a parish book, a gravestone, a receipt. Put "
               "every name in its place on the tree, and that family's quest opens. The families and their quests are invented.",
    "how": [
        "Tap a name, then tap a place on the tree. Tap a filled place to lift the name, or choose another and tap over it to swap.",
        "The founder is at the top. Each person who married in sits beside the family member they married, and children sit below, eldest first.",
        "Every record is true. A mark shows whether it holds yet, is broken, or is still open.",
        "Every tree has exactly one way to fill it that agrees with all its records.",
        "Keys: U undoes, C clears, N goes to the next family, H asks for a suggestion. Every place and name is a button.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every tree is proved to have exactly one answer.",
               "Every family is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full_chapters(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Finish a tree in every chapter.", 5, _visited), ("two_chapters", "Finish every tree in two chapters.", 2, _full_chapters)]


def start(level):
    return {"slots": [None] * len(level["tree"])}


def _where(slots):
    return {name: place for place, name in enumerate(slots) if name is not None}


def solved(level, work):
    where = _where(work["slots"])
    return len(where) == len(level["tree"]) and all(kin.holds(level["tree"], r, where) for r in level["records"])


def move(level, work, request):
    count = len(level["tree"])
    slots, do, slot = list(work["slots"]), request.get("do"), request.get("slot")
    if type(slot) is not int or not 0 <= slot < count:
        return None, "There is no such place."
    if do == "lift":
        if slots[slot] is None:
            return None, "That place is already empty."
        name = level["names"][slots[slot]]
        slots[slot] = None
        return {"slots": slots}, "%s is off the tree." % name
    if do != "put":
        return None, "There is no such move."
    name = request.get("name")
    if type(name) is not int or not 0 <= name < count:
        return None, "There is no such name."
    if slots[slot] == name:
        return None, "That name is already there."
    if name in slots:
        slots[slots.index(name)] = slots[slot]
    slots[slot] = name
    return {"slots": slots}, "%s is on the tree." % level["names"][name]


def clean(level, data):
    count = len(level["tree"])
    if not isinstance(data, dict) or set(data) != {"slots"} or not isinstance(data["slots"], list) or len(data["slots"]) != count:
        return None
    slots = data["slots"]
    if not all(v is None or (type(v) is int and 0 <= v < count) for v in slots):
        return None
    used = [v for v in slots if v is not None]
    return {"slots": list(slots)} if len(used) == len(set(used)) else None


def answer(level, work):
    return {"slots": list(level["answer"])}


def hint(level, work):
    goal, slots, names, tree = level["answer"], work["slots"], level["names"], level["tree"]
    wrong = [p for p in range(len(goal)) if slots[p] is not None and slots[p] != goal[p]]
    place = wrong[0] if wrong else next(p for p in range(len(goal)) if slots[p] != goal[p])
    if wrong:
        nudge = "%s is not the %s." % (names[slots[place]], kin.role(tree, place))
    else:
        about = next((i for i, r in enumerate(level["records"], 1) if goal[place] in kin.named(r)), 1)
        nudge = "Look at record %d." % about
    listed = "; ".join("%s, %s" % (names[n], kin.role(tree, p)) for p, n in enumerate(goal))
    return {"nudge": nudge, "hint": "%s is the %s." % (names[goal[place]], kin.role(tree, place)), "answer": "The whole tree: %s." % listed,
            "marks": {"slot": place, "name": goal[place]}}


def status(level, work):
    if solved(level, work):
        return "The tree is whole, and the family's quest is open."
    where = _where(work["slots"])
    held = sum(1 for r in level["records"] if kin.holds(level["tree"], r, where))
    return "%d of %d names placed. %d of %d records hold." % (len(where), len(level["tree"]), held, len(level["records"]))


def board(level, work, marks):
    tree, where = level["tree"], _where(work["slots"])
    records = []
    for i, record in enumerate(level["records"]):
        value = kin.holds(tree, record, where)
        records.append({"number": i + 1, "source": SOURCES[(i * 3 + len(level["names"][0])) % len(SOURCES)], "text": kin.words(record, level["names"]),
                        "state": "open" if value is None else "holds" if value else "broken"})
    places = [{"born": born, "married": married, "name": work["slots"][p], "role": kin.role(tree, p)} for p, (born, married) in enumerate(tree)]
    return {"places": places, "names": [{"id": i, "name": n, "placed": i in where} for i, n in enumerate(level["names"])], "records": records,
            "quest": level["quest"] if solved(level, work) else "", "marks": marks}
