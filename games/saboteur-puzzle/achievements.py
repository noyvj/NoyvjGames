"""Saboteur Puzzle -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from facts the game keeps (cases closed, seals, crew file beats), never stored on their own, so a loaded save and a played one
cannot disagree. None is timed, hidden, lucky or losable: every case can be reopened, and the best seal only ever rises."""

import cases
import crewfiles

HALF = crewfiles.TOTAL_BEATS // 2

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_name", "First Name", "Close your first case.", "cleared", 1),
    ("ten_cases", "Ten Cases", "Close 10 cases.", "cleared", 10),
    ("chapter_closed", "Chapter Closed", "Close all eight cases of one chapter.", "chapter_best", 8),
    ("all_forty", "All Forty", "Close all 40 cases.", "cleared", cases.TOTAL),
    ("clean_eye", "Clean Eye", "Earn the Clean seal on 5 cases.", "clean", 5),
    ("twenty_clean", "Twenty Clean", "Earn the Clean seal on 20 cases.", "clean", 20),
    ("spotless_log", "Spotless Log", "Earn the Clean seal on all 40 cases (any case can be reopened).", "clean", cases.TOTAL),
    ("no_checks", "No Checks", "Close 5 cases with the contradiction check turned off.", "nochecks", 5),
    ("two_saboteurs", "Two Saboteurs", "Close a case with two saboteurs.", "doubles", 1),
    ("joker_spotted", "Joker Spotted", "Close a case with the Joker marked Could lie in your notebook.", "jokers", 1),
    ("files_half", "Crew Files Half", "Fill 36 of the 72 crew file beats.", "beats", HALF),
    ("files_full", "Crew Files Full", "Fill every crew file (all 72 beats).", "beats", crewfiles.TOTAL_BEATS),
    ("seeds", "Seeds", "Solve 5 Endless cases.", "endless", 5),
    ("second_opinion", "Second Opinion", "Open all three hint steps on one case.", "rungs", 3),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def facts(best, nochecks, jokers, beats, endless_count, asked):
    """`best`: authored case id -> seal (3 is Clean); `asked`: case id -> most hint steps ever opened."""
    done = [i for i in best if i in cases.BY_ID]
    chapters = [sum(1 for i in done if cases.chapter_of(i) == c) for c in range(len(cases.CHAPTERS))]
    return {"cleared": len(done), "chapter_best": max(chapters), "clean": sum(1 for i in done if best[i] == 3), "nochecks": len(nochecks),
            "doubles": sum(1 for i in done if len(cases.BY_ID[i]["answer"]) == 2), "jokers": len(jokers), "beats": len(beats),
            "endless": endless_count, "rungs": max(list(asked.values()) + [0])}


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


def next_goals(fact_values, count=3):
    """The three-goals strip: the nearest unearned achievements, ties in manifest order."""
    open_ones = [a for a in view(fact_values) if not a["earned"]]
    open_ones.sort(key=lambda a: -a["have"] / a["need"])
    return open_ones[:count]
