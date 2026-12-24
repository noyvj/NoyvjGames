"""Circuit Playground -- fourteen achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned`
in the save).

Everything is computed from what the bench already remembers, so a loaded save and a played one can never disagree. None is hidden, none
rewards time or how often you come back, none needs luck, and every one shows a number."""

import discoveries
import jobs
import parts

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_glow", "First Glow", "Light a lamp.", "glow", 1),
    ("drawer_half", "Parts Drawer Half", "Meet 7 kinds of part.", "met", 7),
    ("drawer_full", "Drawer Full", "Meet all 14 parts.", "met", len(parts.ORDER)),
    ("first_job", "First Job", "Finish a Workbench job.", "jobs", 1),
    ("ten_jobs", "Ten Jobs", "Finish 10 jobs.", "jobs", 10),
    ("thirty_jobs", "Thirty Jobs", "Finish every job.", "jobs", len(jobs.ALL)),
    ("series", "Series", "Build a series circuit.", "series", 1),
    ("parallel", "Parallel", "Build a parallel circuit.", "parallel", 1),
    ("divider", "Divider", "Build a voltage divider.", "divider", 1),
    ("ten_found", "Ten Discoveries", "Find 10 named circuits.", "found", 10),
    ("all_found", "All Twenty", "Find all 20 named circuits.", "found", len(discoveries.ALL)),
    ("too_much", "Too Much", "See a part that would burn out, then fix it.", "fixed", 1),
    ("step", "Step", "Charge a capacitor to 90% with Step.", "charged", 1),
    ("second_opinion", "Second Opinion", "Open all three hint steps on one job.", "rung", 3),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL = len(ACHIEVEMENTS)


def facts(bench):
    return {
        "glow": int("lamp_lit" in bench.flags), "met": len(bench.met), "jobs": len(bench.jobs), "found": len(bench.found),
        "series": int("series" in bench.found), "parallel": int("parallel" in bench.found), "divider": int("divider" in bench.found),
        "fixed": int("too_much_fixed" in bench.flags), "charged": int("charged" in bench.flags),
        "rung": max(bench.hints.values(), default=0),
    }


def earned(values):
    """The ids earned right now, in manifest order."""
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if values.get(fact, 0) >= need]


def view(values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def summary(values):
    n = len(earned(values))
    return {"earned": n, "total": TOTAL, "text": "%d of %d achievements earned" % (n, TOTAL)}
