"""Taste Pot: add spoons of kitchen ingredients until every taste sits inside its mark. Rules module for shared/workshop_core.py; no DOM, no clock,
no luck. Every ingredient and taste is made up.

A board is {"spoons": [whole spoons of each ingredient]}. A level's numbers are explained in tools/make_levels.py."""

import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "pot", "pots"
REWARD_TITLE, REWARD_TITLE_ONE = "Recipe cards", "New recipe card"
BEST_WORDS = "with the fewest spoons"

LABELS = {
    "first_solve": "First Taste", "five_solves": "Good Palate", "one_chapter": "A Whole Menu", "half_way": "Half the Recipes",
    "all_solved": "Kitchen Keeper", "own_hands": "By Tongue Alone", "second_opinion": "Second Opinion", "best_one": "Not a Spoon Spare",
    "best_ten": "Thrifty Cook", "best_all": "Every Spoon Counted", "every_chapter": "A Taste of Everything", "blender": "Happy Pairs",
}
ABOUT = {
    "framing": "The healer's kitchen shelf holds jars with made-up names, and the keepers each want their pot to taste just so. Add spoons until every taste "
               "lands inside its mark. All the ingredients are invented, and nothing here is food or health advice.",
    "how": [
        "Each ingredient pushes some tastes up and maybe others down. Use its slider or the + and − buttons to choose how many spoons go in.",
        "Each taste has a mark: a single number or a small range. The pot is done when every taste is inside its mark.",
        "Some pairs blend when both are in the pot and add or take away a little extra. The blend list says which.",
        "The pot only holds so many spoons. A best result uses as few spoons as any recipe can.",
        "Keys: U undoes, C tips the pot out, N goes to the next pot, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every pot is proved to have a recipe.",
               "Every pot is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _blends(workshop):
    return sum(1 for i in workshop.solved_ids if workshop.by_id[i]["pairs"])


EXTRA = [("every_chapter", "Cook a pot in every chapter.", 4, _visited), ("blender", "Cook 5 pots that have a blending pair.", 5, _blends)]


def readings(level, spoons):
    out = [0] * len(level["tastes"])
    for item, count in zip(level["items"], spoons):
        for k, value in enumerate(item["effect"]):
            out[k] += value * count
    for a, b, extra in level["pairs"]:
        if spoons[a] and spoons[b]:
            out = [v + e for v, e in zip(out, extra)]
    return out


def inside(level, spoons):
    """How many tastes sit inside their marks."""
    return sum(lo <= v <= hi for v, (lo, hi) in zip(readings(level, spoons), level["target"]))


def start(level):
    return {"spoons": [0] * len(level["items"])}


def solved(level, work):
    spoons = work["spoons"]
    return 0 < sum(spoons) <= level["pot"] and inside(level, spoons) == len(level["tastes"])


def move(level, work, request):
    count, do, i = len(level["items"]), request.get("do"), request.get("item")
    if type(i) is not int or not 0 <= i < count:
        return None, "There is no such jar."
    spoons = list(work["spoons"])
    if do == "add":
        amount = spoons[i] + 1
    elif do == "take":
        amount = spoons[i] - 1
    elif do == "set":
        amount = request.get("amount")
    else:
        return None, "There is no such move."
    if type(amount) is not int or amount < 0:
        return None, "There is none of that in the pot."
    if amount > level["max_each"]:
        return None, "No more than %d spoons of one jar." % level["max_each"]
    if amount == spoons[i]:
        return None, "That is already how much is in."
    if sum(spoons) - spoons[i] + amount > level["pot"]:
        return None, "The pot holds only %d spoons." % level["pot"]
    spoons[i] = amount
    return {"spoons": spoons}, "%s: %d spoon%s." % (level["items"][i]["name"].capitalize(), amount, "" if amount == 1 else "s")


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"spoons"}:
        return None
    spoons = data["spoons"]
    if not isinstance(spoons, list) or len(spoons) != len(level["items"]):
        return None
    if not all(type(v) is int and 0 <= v <= level["max_each"] for v in spoons) or sum(spoons) > level["pot"]:
        return None
    return {"spoons": list(spoons)}


def answer(level, work):
    return {"spoons": list(level["answer"])}


def score(level, work):
    return sum(work["spoons"])


def par(level):
    return sum(level["answer"])


def score_words(level, work):
    return "%d spoon%s in the pot. The thriftiest recipe uses %d." % (score(level, work), "" if score(level, work) == 1 else "s", par(level))


def _mark_words(lo, hi):
    return "%d" % lo if lo == hi else "%d to %d" % (lo, hi)


def effect_words(level, effect):
    return ", ".join("%s %+d" % (t, v) for t, v in zip(level["tastes"], effect) if v).replace("-", "−") or "nothing"


def status(level, work):
    spoons = work["spoons"]
    if solved(level, work):
        return "Every taste is inside its mark. The pot is just right."
    return "%d of %d spoons in the pot. %d of %d tastes inside their marks." % (sum(spoons), level["pot"], inside(level, spoons), len(level["tastes"]))


def hint(level, work):
    spoons, goal = work["spoons"], level["answer"]
    now = readings(level, spoons)
    off = [k for k, (lo, hi) in enumerate(level["target"]) if not lo <= now[k] <= hi] or [0]
    k = off[0]
    lo, hi = level["target"][k]
    wrong = [i for i in range(len(goal)) if spoons[i] != goal[i]]
    i = max(wrong, key=lambda j: (abs(goal[j] - spoons[j]), -j)) if wrong else 0
    item = level["items"][i]["name"]
    recipe = ", ".join("%d %s" % (n, level["items"][j]["name"]) for j, n in enumerate(goal) if n)
    return {"nudge": "Look at %s first: the mark is %s and the pot reads %d." % (level["tastes"][k], _mark_words(lo, hi), now[k]),
            "hint": "A thrifty pot uses exactly %d spoon%s of %s." % (goal[i], "" if goal[i] == 1 else "s", item),
            "answer": "One thrifty recipe: %s." % recipe, "marks": {"item": i}}


def board(level, work, marks):
    spoons = work["spoons"]
    now = readings(level, spoons)
    tastes = [{"name": t, "now": now[k], "lo": lo, "hi": hi, "mark": _mark_words(lo, hi), "ok": lo <= now[k] <= hi}
              for k, (t, (lo, hi)) in enumerate(zip(level["tastes"], level["target"]))]
    items = [{"name": item["name"], "effect": effect_words(level, item["effect"]), "count": spoons[i], "max": level["max_each"]}
             for i, item in enumerate(level["items"])]
    pairs = [{"words": "%s with %s: %s" % (level["items"][a]["name"], level["items"][b]["name"], effect_words(level, extra)),
              "on": bool(spoons[a] and spoons[b])} for a, b, extra in level["pairs"]]
    return {"tastes": tastes, "items": items, "pairs": pairs, "pot": level["pot"], "used": sum(spoons), "marks": marks}
