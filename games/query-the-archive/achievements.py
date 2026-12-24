"""Query the Archive -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

Everything is computed from the record (filed queries, clean / unaided / tidy lists, the Clause Drawer, hint rungs and the one refusal flag), never
stored separately. None is hidden, none rewards time, none needs luck, every one shows a number, and none can be lost. A slip already filed can be
taken for a fresh attempt ("Fresh page"), so no first try is ever the last one."""

import drawer
import slips

NEEDED_CLEAN = 10
NEEDED_UNAIDED = 10
NEEDED_TIDY = 5

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_slip", "First Slip", "File your first request slip.", "filed", 1),
    ("ten_slips", "Ten Slips", "File 10 slips.", "filed", 10),
    ("shelf_done", "Shelf Done", "File all six slips of one shelf.", "best_shelf", 6),
    ("full_archive", "Full Archive", "File all thirty-six slips.", "filed", slips.TOTAL),
    ("clean_search", "Clean Search", "Be right on the first Search 10 times.", "clean", NEEDED_CLEAN),
    ("exact_words", "Exact Words", "File 10 slips without opening a hint.", "unaided", NEEDED_UNAIDED),
    ("drawer_half", "Drawer Half", "Collect 10 query words in the Clause Drawer.", "clauses", 10),
    ("drawer_full", "Drawer Full", "Collect all 20 query words.", "clauses", drawer.TOTAL),
    ("counted", "Counted", "Use COUNT, SUM, AVG, MIN and MAX.", "aggregates", len(drawer.AGGREGATES)),
    ("grouped", "Grouped", "File a slip with GROUP BY.", "grouped", 1),
    ("joined", "Joined", "File a slip with JOIN.", "joined", 1),
    ("refused", "Tried and Refused", "Ask the Archive to change something, once. It will say no, kindly.", "refused", 1),
    ("tidy_query", "Tidy Query", "File 5 slips with a query as short as the model answer.", "tidy", NEEDED_TIDY),
    ("second_opinion", "Second Opinion", "Open all three hints on one slip.", "full_ladder", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def facts(record):
    """The numbers every achievement is read from. `record` has: filed (id -> query), clean, unaided, tidy, clauses, rungs, refused."""
    filed = [i for i in record["filed"] if i in slips.BY_ID]
    per_shelf = {}
    for slip_id in filed:
        shelf = slips.BY_ID[slip_id]["shelf"]
        per_shelf[shelf] = per_shelf.get(shelf, 0) + 1
    words = [drawer.used(record["filed"][i]) for i in filed]
    return {"filed": len(filed), "best_shelf": max(per_shelf.values(), default=0), "clean": len(record["clean"]), "unaided": len(record["unaided"]),
            "tidy": len(record["tidy"]), "clauses": len(record["clauses"]),
            "aggregates": sum(1 for name in drawer.AGGREGATES if name in record["clauses"]),
            "grouped": sum(1 for w in words if "GROUP BY" in w), "joined": sum(1 for w in words if "JOIN" in w),
            "refused": 1 if record["refused"] else 0, "full_ladder": sum(1 for n in record["rungs"].values() if n >= 3)}


def earned(fact_values):
    """The ids earned right now, in manifest order."""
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


def goals(fact_values, count=3):
    """The next goals: the first unearned achievements, in any order, each with its number."""
    return [a for a in view(fact_values) if not a["earned"]][:count]
