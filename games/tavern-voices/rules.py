"""Overheard at the Stove: give each remark back to the regular who said it, from their speaking habits. Rules module for shared/workshop_core.py; no
DOM, no clock, no luck. Every regular and remark is made up.

A board is {"who": [speaker index or null, one per remark]}. The habit logic is talk.py."""

import levels
import talk

CHAPTERS = levels.CHAPTERS
THING, THINGS = "evening", "evenings"
REWARD_TITLE, REWARD_TITLE_ONE = "Regulars' mugs", "New mug on the hooks"

LABELS = {
    "first_solve": "Good Ear", "five_solves": "Knows the Voices", "one_chapter": "A Full Bench", "half_way": "Half the Parish",
    "all_solved": "Every Voice by Heart", "own_hands": "Sharp Hearing", "second_opinion": "Second Opinion",
    "every_chapter": "Every Corner", "two_chapters": "Two Corners Known",
}
ABOUT = {
    "framing": "You were half asleep by the stove and caught a run of remarks, but not who said what. You know how these people talk. "
               "All the regulars and everything they say are invented.",
    "how": [
        "Tap a regular, then tap a remark. Tap a named remark with nobody chosen to take the name off.",
        "Each regular says exactly one remark. The remarks are numbered in the order you heard them.",
        "Read the habits against the words themselves: a question ends with a question mark, a number is a number word (half and dozen count), and food includes drink and salt "
               "(but not the name of a meal, such as breakfast or supper).",
        "Weather means rain, snow, hail, wind, fog, frost, sun, storms, thaws and clouds. Cold on its own is not weather.",
        "In counting words, short words count too, and a word such as there's counts as one.",
        "A mark beside each habit shows whether it is kept, broken, or still open.",
        "Keys: up and down move between remarks, U undoes, C clears, N goes to the next evening, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every evening is proved to have exactly one answer.",
               "Every evening is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full_chapters(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Name the speakers on an evening in every chapter.", 4, _visited),
         ("two_chapters", "Finish every evening in two chapters.", 2, _full_chapters)]


def start(level):
    return {"who": [None] * len(level["remarks"])}


def solved(level, work):
    who = work["who"]
    return None not in who and all(talk.holds(level, who, c) for c in level["clues"])


def move(level, work, request):
    count = len(level["remarks"])
    who, do, remark = list(work["who"]), request.get("do"), request.get("remark")
    if type(remark) is not int or not 0 <= remark < count:
        return None, "There is no such remark."
    if do == "lift":
        if who[remark] is None:
            return None, "That remark has no name yet."
        who[remark] = None
        return {"who": who}, "Name taken off."
    if do != "put":
        return None, "There is no such move."
    speaker = request.get("speaker")
    if type(speaker) is not int or not 0 <= speaker < count:
        return None, "There is no such regular."
    if who[remark] == speaker:
        return None, "That remark already has that name."
    if speaker in who:
        who[who.index(speaker)] = who[remark]
    who[remark] = speaker
    return {"who": who}, "Remark %d given to %s." % (remark + 1, level["speakers"][speaker])


def clean(level, data):
    count = len(level["remarks"])
    if not isinstance(data, dict) or set(data) != {"who"} or not isinstance(data["who"], list) or len(data["who"]) != count:
        return None
    who = data["who"]
    if not all(v is None or (type(v) is int and 0 <= v < count) for v in who):
        return None
    used = [v for v in who if v is not None]
    return {"who": list(who)} if len(used) == len(set(used)) else None


def answer(level, work):
    return {"who": list(level["home"])}


def status(level, work):
    who = work["who"]
    if solved(level, work):
        return "Every habit fits. You know who said what."
    broken = sum(talk.holds(level, who, c) is False for c in level["clues"])
    return "%d of %d remarks named. %s" % (sum(v is not None for v in who), len(who),
                                           "No habit is broken." if not broken else "%d habit%s broken." % (broken, " is" if broken == 1 else "s are"))


def hint(level, work):
    goal, who, names = level["home"], work["who"], level["speakers"]
    wrong = [r for r in range(len(goal)) if who[r] is not None and who[r] != goal[r]]
    if wrong:
        remark, nudge = wrong[0], "Remark %d has the wrong name." % (wrong[0] + 1)
    else:
        remark = next((r for r in range(len(goal)) if who[r] is None), 0)
        note = next((c for c in level["clues"] if c[0] in ("always", "never") and c[1] == goal[remark]), level["clues"][0])
        nudge = "Listen for this: %s" % talk.words(level, note)
    return {"nudge": nudge, "hint": "Remark %d was said by %s." % (remark + 1, names[goal[remark]]),
            "answer": "In the order heard: %s." % ", ".join(names[s] for s in goal), "marks": {"remark": remark, "speaker": goal[remark]}}


def board(level, work, marks):
    who = work["who"]
    states = {True: "kept", False: "broken", None: "open"}
    habits = [{"words": talk.words(level, c), "state": states[talk.holds(level, who, c)]} for c in level["clues"]]
    return {"speakers": list(level["speakers"]), "remarks": list(level["remarks"]), "who": list(who), "habits": habits, "marks": marks}
