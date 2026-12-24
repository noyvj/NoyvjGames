"""Water Works -- achievements (the hub-wide framework: `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from facts the game already keeps (each valley's best stamp and the plans that proved it), never stored on their own. None is timed,
hidden, lucky or losable, and every one can be earned on every difficulty."""

import model
import valleys

COUNT = 10

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_water", "First Water", "Bring clean water to a town.", "water", 1),
    ("settled", "Settled", "Find a first plan that leaves no voice Troubled.", "settled", 1),
    ("ten_valleys", "Ten Valleys", "Settle 10 valleys.", "settled", COUNT),
    ("all_valleys", "Thirty-Six Valleys", "Settle all 36 valleys.", "settled", valleys.TOTAL),
    ("common_ground", "Common Ground", "Earn Common ground in 10 valleys.", "common", COUNT),
    ("fair_share", "Fair Share", "Earn Fair share in 10 valleys.", "fair", COUNT),
    ("all_fair", "All Fair", "Earn Fair share in every one of the 36 valleys.", "fair", valleys.TOTAL),
    ("voices_heard", "Voices Heard", "Meet 12 people for the Voices Book.", "met", 12),
    ("whole_book", "Whole Book", "Meet all 36 people.", "met", valleys.TOTAL),
    ("marsh_done", "Reed Marsh Done", "Settle every valley of Reed Marsh.", "marsh", len(valleys.CHAPTERS[2]["valleys"])),
    ("river_done", "Long River Done", "Settle every valley of The Long River.", "river", len(valleys.CHAPTERS[3]["valleys"])),
    ("dry_done", "Dry Years Done", "Settle every valley of the Dry Years.", "dry", len(valleys.CHAPTERS[4]["valleys"])),
    ("cheap_fair", "Cheap and Fair", "Earn Fair share while spending no more than four fifths of the budget.", "cheap", 1),
    ("both_years", "Both Years", "In a Dry Years valley, leave every voice Content in the normal year and in the dry year too.", "both", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def facts(stamps, met, cheap, both, water):
    """`stamps`: valley id -> best stamp; `met`, `cheap`, `both`: valley ids; `water`: a town has had clean water."""
    done = [i for i, s in stamps.items() if s >= model.SETTLED]
    return {"water": int(bool(water)), "settled": len(done), "common": sum(1 for s in stamps.values() if s >= model.COMMON),
            "fair": sum(1 for s in stamps.values() if s >= model.FAIR), "met": len(met), "marsh": valleys.settled_in(2, done),
            "river": valleys.settled_in(3, done), "dry": valleys.settled_in(4, done), "cheap": int(bool(cheap)), "both": int(bool(both))}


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
