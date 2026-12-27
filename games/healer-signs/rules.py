"""Fog Casebook: work out which invented ailments together leave exactly the signs a visitor shows. Rules module for shared/workshop_core.py; no DOM.

A board is {"marks": [0 undecided, 1 they have it, 2 not this; one per ailment], "told": the visitor has been told, "tries": times told}. The
adding up of signs is casebook.py."""

import casebook
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "case", "cases"
REWARD_TITLE, REWARD_TITLE_ONE = "Casebook pages", "New casebook page"
BEST_WORDS = "right the first time"
BLANK, HAVE, NOT = 0, 1, 2
STRENGTH = {0: "not at all", 1: "faintly", 2: "strongly", None: "cannot say"}

LABELS = {
    "first_solve": "First Visitor", "five_solves": "A Steady Manner", "one_chapter": "A Full Chapter", "half_way": "Half the Casebook",
    "all_solved": "Keeper of the Casebook", "own_hands": "Trust My Own Eyes", "second_opinion": "Second Opinion", "best_one": "Heard Properly",
    "best_ten": "Few Questions", "best_all": "Never a Wrong Word", "every_chapter": "All Kinds of Weather", "quiet_one": "The Quiet Sign",
}
ABOUT = {
    "framing": "Visitors come to the hut with odd troubles that only happen in this forest. Read the signs, look through the casebook and tell them "
               "what it is. Every ailment here is made up, and nothing is medical advice.",
    "how": [
        "The visitor's card lists what they show. The casebook lists which signs each ailment causes.",
        "Mark an ailment as one they have, or as not this one (a note to yourself), then press Tell the visitor.",
        "A visitor may have more than one ailment. Signs add up: two ailments causing the same sign make it show strongly.",
        "Some ailments hush a sign: if the visitor has one, that sign does not show at all, whatever else causes it.",
        "Exactly one answer fits. Telling a wrong one costs nothing; a best result is being right the first time.",
        "Keys: U undoes, C clears, N goes to the next case, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every case is proved to have exactly one answer.",
               "Every case is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _quiet(workshop):
    return sum(1 for i in workshop.solved_ids if any(a["hush"] for a in workshop.by_id[i]["ailments"]))


EXTRA = [("every_chapter", "Solve a case in every chapter.", 4, _visited), ("quiet_one", "Solve 5 cases where a sign can be hushed.", 5, _quiet)]


def picked(work):
    return [i for i, m in enumerate(work["marks"]) if m == HAVE]


def start(level):
    return {"marks": [BLANK] * len(level["ailments"]), "told": False, "tries": 0}


def solved(level, work):
    return work["told"] and picked(work) == level["answer"]


def move(level, work, request):
    do = request.get("do")
    if do == "tell":
        if not picked(work):
            return None, "Mark at least one ailment first."
        if work["told"]:
            return None, "You have just told them that."
        new = {"marks": list(work["marks"]), "told": True, "tries": min(work["tries"] + 1, 999)}
        return new, "That explains every sign. The visitor looks relieved." if picked(new) == level["answer"] else \
            "The visitor shakes their head: that does not match every sign."
    i, to = request.get("item"), request.get("to")
    if do != "mark" or type(i) is not int or not 0 <= i < len(level["ailments"]) or type(to) is not int or to not in (BLANK, HAVE, NOT):
        return None, "There is no such move."
    if work["marks"][i] == to:
        return None, "It is already marked that way."
    marks = list(work["marks"])
    marks[i] = to
    words = {BLANK: "%s is undecided again.", HAVE: "You think they have %s.", NOT: "Not %s, you think."}[to]
    return {"marks": marks, "told": False, "tries": work["tries"]}, words % level["ailments"][i]["name"]


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"marks", "told", "tries"} or type(data["told"]) is not bool:
        return None
    marks, tries = data["marks"], data["tries"]
    if not isinstance(marks, list) or len(marks) != len(level["ailments"]) or any(type(m) is not int or m not in (BLANK, HAVE, NOT) for m in marks):
        return None
    if type(tries) is not int or not 0 <= tries <= 999 or (data["told"] and not tries):
        return None
    return {"marks": list(marks), "told": data["told"], "tries": tries}


def answer(level, work):
    marks = [HAVE if i in level["answer"] else BLANK for i in range(len(level["ailments"]))]
    return {"marks": marks, "told": True, "tries": min(work["tries"] + 1, 999)}


def score(level, work):
    return work["tries"]


def par(level):
    return 1


def score_words(level, work):
    return "Told %d time%s. The best result is right the first time." % (work["tries"], "" if work["tries"] == 1 else "s")


def _number_words(counts):
    names = {1: "one", 2: "two", 3: "three"}
    if len(counts) == 1:
        return "exactly %s ailment%s" % (names[counts[0]], "" if counts[0] == 1 else "s")
    return "from %s to %s ailments" % (names[counts[0]], names[counts[-1]])


def status(level, work):
    if solved(level, work):
        return "The casebook page is filled in."
    n = len(picked(work))
    text = "The visitor has %s. You have marked %d." % (_number_words(level["counts"]), n)
    return text + (" What you told them does not match every sign." if work["told"] else "")


def hint(level, work):
    ails, shown, goal = level["ailments"], level["shown"], level["answer"]
    seen = [s for s, v in enumerate(shown) if v]
    s = min(seen, key=lambda x: (sum(x in a["signs"] for a in ails), x))
    causes = [a["name"] for a in ails if s in a["signs"]]
    nudge = "Start with the rarest sign they show: %s. Only %s can cause it." % (level["signs"][s], " and ".join(causes))
    missing = [i for i in goal if work["marks"][i] != HAVE]
    extra = [i for i in picked(work) if i not in goal]
    if missing:
        words, marks = "%s is part of the answer." % ails[missing[0]]["name"].capitalize(), {"item": missing[0]}
    elif extra:
        words, marks = "%s is not part of the answer." % ails[extra[0]]["name"].capitalize(), {"item": extra[0]}
    else:
        words, marks = "Your marks are right. Press Tell the visitor.", {}
    return {"nudge": nudge, "hint": words, "answer": "They have %s." % " and ".join(ails[j]["name"] for j in goal), "marks": marks}


def board(level, work, marks):
    mine = casebook.combine(level, picked(work)) if work["told"] else None
    signs = [{"name": name, "shown": STRENGTH[level["shown"][s]] if level["strengths"] or level["shown"][s] in (0, None) else "yes",
              "yours": None if mine is None else (STRENGTH[mine[s]] if level["strengths"] or not mine[s] else "yes"),
              "fits": None if mine is None or level["shown"][s] is None else mine[s] == level["shown"][s]}
             for s, name in enumerate(level["signs"])]
    ails = [{"id": i, "name": a["name"], "signs": [level["signs"][s] for s in a["signs"]], "hush": [level["signs"][s] for s in a["hush"]],
             "mark": work["marks"][i]} for i, a in enumerate(level["ailments"])]
    return {"visitor": level["visitor"], "signs": signs, "ailments": ails, "told": work["told"], "tries": work["tries"],
            "picked": len(picked(work)), "marks": marks}
