"""Night Cameras -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save) and the three
next goals.

All 14 are computed from facts the game keeps (cases closed, seals, cameras used, notes, areas, one flag), never stored on their own, so a loaded save and
a played one cannot disagree. None is timed, hidden, lucky or losable."""

import cases

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_case", "First Case", "Close your first case.", "closed", 1),
    ("ten_cases", "Ten Cases", "Close 10 cases.", "closed", 10),
    ("chapter_closed", "Chapter Closed", "Close all six cases of any chapter.", "best_chapter", 6),
    ("whole_night", "Whole Night", "Close all 36 cases.", "closed", cases.TOTAL),
    ("clean_eye", "Clean Eye", "Get the first answer right in 5 cases.", "clean", 5),
    ("twenty_clean", "Twenty Clean", "Get the first answer right in 20 cases.", "clean", 20),
    ("spotless", "Spotless Log", "A Clean seal on every case (play a case again to better its seal).", "clean", cases.TOTAL),
    ("right_camera", "Right Camera", "Close 5 cases having watched only as many cameras as the case needs.", "few", 5),
    ("blind_corner", "Blind Corner Cleared", "Close a case where a camera dropped out (Tampered Footage).", "down", 1),
    ("two_events", "Two Events", "Close a night that held two events.", "two", 1),
    ("book_half", "Night Book Half", "Collect 20 notes in the Night Book.", "notes", 20),
    ("book_full", "Night Book Full", "Collect all 40 notes in the Night Book.", "notes", cases.NOTES_TOTAL),
    ("second_opinion", "Second Opinion", "Open all three suggestions on one case.", "opinion", 1),
    ("quiet_building", "Quiet Building", "Light all six areas on the annex map.", "areas", 6),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def facts(best, opinion):
    """`best`: case id -> {"grade": 0..2, "few": bool}; `opinion`: were all three suggestions ever open on one case."""
    done = [i for i in best if i in cases.BY_ID]
    per_chapter = [sum(1 for i in done if cases.CHAPTER_OF[i] == n) for n in range(len(cases.CHAPTERS))]
    return {
        "closed": len(done),
        "best_chapter": max(per_chapter),
        "clean": sum(1 for i in done if best[i]["grade"] == 0),
        "few": sum(1 for i in done if best[i]["few"]),
        "down": sum(1 for i in done if cases.BY_ID[i].get("down")),
        "two": sum(1 for i in done if len(cases.BY_ID[i]["events"]) > 1),
        "notes": sum(len(cases.BY_ID[i]["events"]) for i in done),
        "opinion": int(bool(opinion)),
        "areas": len({cases.BY_ID[i]["area"] for i in done}),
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


def goals(rows, count=3):
    """The next few unearned achievements, the nearest to done first."""
    left = [r for r in rows if not r["earned"]]
    left.sort(key=lambda r: -r["have"] / r["need"])
    return left[:count]
