"""Food Bank -- achievements (the hub-wide framework: `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from facts the game already keeps (each week's best stamp and the plans that proved it), never stored on their own. None is timed,
hidden, lucky or losable, and every one can be earned on every difficulty."""

import households
import state as records
import weeks

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_box", "First Box", "Pack a box that gives a household everything it needs to get by.", "served", 1),
    ("covered", "Covered", "Cover a week: every household gets their core food.", "covered", 1),
    ("ten_weeks", "Ten Weeks", "Cover 10 weeks.", "covered", 10),
    ("twenty_weeks", "Twenty Weeks", "Cover 20 weeks.", "covered", 20),
    ("all_weeks", "All Thirty-Six", "Cover all 36 weeks.", "covered", weeks.TOTAL),
    ("full_week", "Full Week", "Make 10 Full weeks, where every need and every wish is met.", "full", 10),
    ("every_season", "Every Season Covered", "Cover at least one week in each of the six seasons.", "seasons", len(weeks.SEASONS)),
    ("thrifty", "Thrifty", "Make 5 Full weeks with a tenth of the money left over.", "thrift", 5),
    ("allergy_safe", "Allergy Safe", "Cover 20 weeks without ever trying to pack something a household cannot eat.", "clean", 20),
    ("neighbours", "Neighbours Book", "Fill in 12 people in the Neighbours Book.", "people", 12),
    ("whole_book", "Whole Book", "Fill in all 24 people in the Neighbours Book.", "people", len(households.PEOPLE)),
    ("summer_gap", "Summer Gap Closed", "Cover all six weeks of the Summer Holidays.", "summer", 6),
    ("big_week", "The Big Week", "Cover all six weeks of The Big Week.", "big", 6),
    ("quiet_hands", "Quiet Hands", "Have 500 meals packed across your best week plans.", "meals", 500),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def facts(state):
    """The numbers every achievement and the stats strip are worked out from."""
    done = state.done()
    return {
        "served": sum(len(b) for b in state.served.values()), "covered": len(done),
        "full": sum(1 for s in state.stamps.values() if s >= 2), "par": sum(1 for s in state.stamps.values() if s >= 3),
        "seasons": sum(1 for i in range(len(weeks.SEASONS)) if weeks.covered_in(i, done)), "thrift": len(state.with_kind("thrift")),
        "clean": len(state.with_kind("clean")), "people": len(state.met()), "summer": weeks.covered_in(4, done),
        "big": weeks.covered_in(5, done), "families": sum(1 for h in households.HOUSEHOLDS if state.served_weeks(h["id"])),
        "meals": sum(records.portions(r["best"]) for r in state.records.values() if "best" in r),
    }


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
