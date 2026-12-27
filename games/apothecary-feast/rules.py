"""Feast Plan: choose a dish for each course so the guests are pleased and nobody is served what they avoid. Rules module for
shared/workshop_core.py; no DOM, no clock, no luck.

A board is {"menu": [dish index or null per course]}. The judging is table.py."""

import levels
import table

CHAPTERS = levels.CHAPTERS
THING, THINGS = "feast", "feasts"
REWARD_TITLE, REWARD_TITLE_ONE = "Guests' keepsakes", "A keepsake from a guest"
BEST_WORDS = "with the table as happy as it can be"

LABELS = {
    "first_solve": "First Supper", "five_solves": "Warm Table", "one_chapter": "A Season of Suppers", "half_way": "Half the Year",
    "all_solved": "Keeper of the Table", "own_hands": "Knows Every Guest", "second_opinion": "Second Opinion", "best_one": "Seconds All Round",
    "best_ten": "The Talk of the Town", "best_all": "Feasts to Remember", "every_chapter": "A Guest at Every Table", "honour": "Seat of Honour",
}
ABOUT = {
    "framing": "The town is coming to supper. Each guest has foods they love and foods they will not touch. Plan the courses, and the pleased ones leave "
               "a small keepsake, the sort of thing you might one day give back. The guests and dishes are invented.",
    "how": [
        "Tap a dish to serve it for its course. Tap another to change it; tap the served dish again to take it off.",
        "Every guest must like at least as many courses as the card says, and nobody may be served a food they avoid.",
        "Some feasts add a purse of coins, no food in two courses running, or a guest of honour who must like the last course.",
        "Table joy counts each liked course for each guest. A best result has the most joy any menu keeping the rules can have.",
        "Keys: U undoes, C clears, N goes to the next feast, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every feast is proved to have a menu.",
               "Every feast is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _honoured(workshop):
    return sum(1 for i in workshop.solved_ids if workshop.by_id[i]["honoured"] is not None)


EXTRA = [("every_chapter", "Plan a feast in every chapter.", 4, _visited), ("honour", "Plan 3 feasts with a guest of honour.", 3, _honoured)]


def start(level):
    return {"menu": [None] * len(level["courses"])}


def solved(level, work):
    return table.valid(level, work["menu"])


def move(level, work, request):
    do, c = request.get("do"), request.get("course")
    if type(c) is not int or not 0 <= c < len(level["courses"]):
        return None, "There is no such course."
    course, menu = level["courses"][c], list(work["menu"])
    if do == "remove":
        if menu[c] is None:
            return None, "Nothing is planned for that course."
        menu[c] = None
        return {"menu": menu}, "%s taken off." % course["name"]
    d = request.get("dish")
    if do != "serve" or type(d) is not int or not 0 <= d < len(course["dishes"]):
        return None, "There is no such dish."
    if menu[c] == d:
        return None, "That is already planned."
    menu[c] = d
    return {"menu": menu}, "%s: %s." % (course["name"], course["dishes"][d]["name"])


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"menu"} or not isinstance(data["menu"], list) or len(data["menu"]) != len(level["courses"]):
        return None
    if not all(d is None or (type(d) is int and 0 <= d < len(c["dishes"])) for d, c in zip(data["menu"], level["courses"])):
        return None
    return {"menu": list(data["menu"])}


def answer(level, work):
    return {"menu": list(level["answer"])}


def score(level, work):
    return par(level) + level["joy"] - table.joy(level, work["menu"])


def par(level):
    return 0


def score_words(level, work):
    return "Table joy %d; the happiest menu that keeps the rules has %d." % (table.joy(level, work["menu"]), level["joy"])


def status(level, work):
    menu = work["menu"]
    if solved(level, work):
        return "Every rule is kept and the plates come back clean."
    broken = sum(state == "broken" for _, state in table.checks(level, menu))
    text = "%d of %d courses planned." % (sum(d is not None for d in menu), len(menu))
    return text + ("" if not broken else " %d rule%s broken." % (broken, " is" if broken == 1 else "s are"))


def hint(level, work):
    goal, menu = level["answer"], work["menu"]
    wrong = [c for c in range(len(goal)) if menu[c] != goal[c]] or [0]
    c = wrong[0]
    fussy = max(level["guests"], key=lambda g: len(g["avoids"]))
    nudge = ("Start with %s, who avoids %s: rule out those dishes." % (fussy["name"], " and ".join(fussy["avoids"]))
             if fussy["avoids"] else "Look for a dish that pleases more than one guest.")
    dish = level["courses"][c]["dishes"][goal[c]]["name"]
    return {"nudge": nudge, "hint": "In a very happy menu, the %s is %s." % (level["courses"][c]["name"].lower(), dish),
            "answer": "; ".join("%s: %s" % (x["name"], x["dishes"][goal[i]]["name"]) for i, x in enumerate(level["courses"])) + ".",
            "marks": {"course": c, "dish": goal[c]}}


def board(level, work, marks):
    menu = work["menu"]
    guests = [dict(g, pleased=table.pleased(level, menu, i), upset=bool(table.refused(level, menu, i))) for i, g in enumerate(level["guests"])]
    courses = [{"name": c["name"], "dishes": [dict(d, served=menu[i] == k) for k, d in enumerate(c["dishes"])]} for i, c in enumerate(level["courses"])]
    return {"guests": guests, "courses": courses, "rules": [{"words": w, "state": s} for w, s in table.checks(level, menu)],
            "need": level["need"], "purse": level["purse"], "cost": table.cost(level, menu), "joy": table.joy(level, menu), "marks": marks}
