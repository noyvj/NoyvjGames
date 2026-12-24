"""Repair the Ship's Code: achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All are computed from facts in the progress, so a loaded save and a played one can never disagree. None is hidden, timed or lucky, none can be lost and every
one can still be earned late: Reset gives any system a fresh try for the ones about first runs, hints and tidy repairs."""

import levels

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_green", "First Green", "Fix your first system.", "fixed", 1),
    ("ten_systems", "Ten Systems", "Fix 10 systems.", "fixed", 10),
    ("chapter_online", "Chapter Online", "Fix every system in one chapter.", "chapter", 1),
    ("wren_awake", "Wren Awake", "Fix all 36 systems.", "fixed", levels.TOTAL),
    ("all_ticks", "All Ticks", "Fix 5 systems with every test green on the first Run (Reset gives a fresh first Run).", "clean", 5),
    ("careful_reading", "Careful Reading", "Open a failing test before you press Run, 10 times.", "careful", 10),
    ("bug_hunter", "Bug Hunter", "Meet 3 kinds of bug.", "kinds", 3),
    ("full_bestiary", "Full Bestiary", "Meet all 12 kinds of bug.", "kinds", 12),
    ("no_peeking", "No Peeking", "Fix a whole chapter with no hint past the Nudge (Reset gives a fresh try).", "unaided", 1),
    ("loop_tamer", "Loop Tamer", "Fix all the loop systems (the Repeats chapter).", "loops", 6),
    ("word_smith", "Word Smith", "Fix all the string systems (the Words chapter).", "words", 6),
    ("home_run", "Home Run", "Fix the Home Run system.", "homerun", 1),
    ("tidy_fix", "Tidy Fix", "Fix a system by changing only the buggy lines.", "tidy", 1),
    ("second_opinion", "Second Opinion", "See all three hint rungs on one system.", "rungs", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)


def facts(state):
    """The numbers every achievement is read from. `state` has fixed, clean, unaided, tidy (lists of level ids), rungs {id: n} and careful."""
    fixed = set(state["fixed"])
    unaided = set(state["unaided"])
    kinds = {levels.BY_ID[lid]["bug"] for lid in fixed}

    def done(chapter, pool):
        return sum(1 for lv in levels.CHAPTERS[chapter]["levels"] if lv["id"] in pool)

    return {"fixed": len(fixed), "kinds": len(kinds), "clean": len(state["clean"]), "careful": state["careful"], "tidy": len(state["tidy"]),
            "chapter": int(any(done(c, fixed) == 6 for c in range(6))), "unaided": int(any(done(c, unaided) == 6 for c in range(6))),
            "loops": done(2, fixed), "words": done(4, fixed), "homerun": int("s6" in fixed),
            "rungs": sum(1 for n in state["rungs"].values() if n >= 3)}


def earned(fact_values):
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if fact_values.get(fact, 0) >= need]


def view(fact_values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(fact_values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def goals(fact_values):
    """The next three not yet earned, in list order."""
    return [a for a in view(fact_values) if not a["earned"]][:3]


def summary(fact_values):
    n = len(earned(fact_values))
    return {"earned": n, "total": len(ACHIEVEMENTS), "text": "%d of %d achievements earned" % (n, len(ACHIEVEMENTS))}
