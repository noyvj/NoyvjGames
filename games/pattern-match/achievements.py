"""Pattern Match -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from facts kept by the game (tapes cleared, par marks, tools, hint rungs), never stored on their own, so a loaded save and a played
one cannot disagree. None is timed, hidden, lucky or losable; "No Hints" stays possible forever through a tape's "Try again without hints" button."""

import tapes
import toolbox

PAR_SOME = 5
PAR_MANY = 30

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_catch", "First Catch", "Clear your first tape.", "cleared", 1),
    ("ten_tapes", "Ten Tapes", "Clear 10 tapes.", "cleared", 10),
    ("chapter_clear", "Chapter Clear", "Clear all six tapes of one chapter.", "chapter_best", 6),
    ("whole_sky", "Whole Sky", "Clear all 36 tapes.", "cleared", tapes.TOTAL),
    ("par", "Par", "Earn %d par marks (a pattern as short as the shortest known)." % PAR_SOME, "pars", PAR_SOME),
    ("thirty_par", "Thirty Par", "Earn %d par marks." % PAR_MANY, "pars", PAR_MANY),
    ("toolbox_half", "Toolbox Half", "Collect 9 tools.", "tools", 9),
    ("toolbox_full", "Toolbox Full", "Collect all %d tools." % toolbox.TOTAL, "tools", toolbox.TOTAL),
    ("no_hints", "No Hints", "Clear a whole chapter with no Hint or Answer rung open (any tape can be tried again without them).", "unaided_best", 6),
    ("edge_case", "Edge Case", "Clear a tape using an anchor (^, $ or \\b).", "anchor", 1),
    ("either_way", "Either Way", "Clear a tape using |.", "either", 1),
    ("pulled_out", "Pulled Out", "Clear your first Pull It Out tape.", "extracts", 1),
    ("practice_ten", "Practice Ten", "Clear 10 practice tapes.", "practice", 10),
    ("second_opinion", "Second Opinion", "Open all three hint rungs on one tape.", "rungs", 3),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)
ANCHORS = ("start", "end", "boundary")


def facts(cleared, pars, tools, unaided, asked, practice_count):
    """`cleared`, `pars`, `unaided`: tape ids; `tools`: tool ids; `asked`: tape id -> highest rung ever opened."""
    by_chapter = [[t["id"] for t in chapter["tapes"]] for chapter in tapes.CHAPTERS]
    done = [i for i in cleared if i in tapes.BY_ID]
    return {"cleared": len(done), "pars": sum(1 for i in pars if i in tapes.BY_ID), "tools": len(set(tools) & set(toolbox.IDS)),
            "chapter_best": max(sum(1 for i in ids if i in done) for ids in by_chapter),
            "unaided_best": max(sum(1 for i in ids if i in unaided) for ids in by_chapter),
            "anchor": int(any(a in tools for a in ANCHORS)), "either": int("either" in tools),
            "extracts": sum(1 for i in done if tapes.BY_ID[i]["labels"]), "practice": practice_count,
            "rungs": max(list(asked.values()) + [0])}


def earned(fact_values):
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if fact_values.get(fact, 0) >= need]


def view(fact_values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(fact_values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def summary(fact_values):
    n = len(earned(fact_values))
    return {"earned": n, "total": TOTAL_ACHIEVEMENTS, "text": "%d of %d achievements earned" % (n, TOTAL_ACHIEVEMENTS)}
