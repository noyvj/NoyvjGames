"""Tern Locker -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from facts the game keeps (which modules were opened, and from which seat), never stored on their own. None is timed, hidden, lucky or
losable. The two "together" ones count jobs opened from a two-player seat: a friend, or your own second screen, so nobody has to find a partner."""

import jobs

ACHIEVEMENTS = (
    ("first_lock", "First Lock", "Open your first job.", "opened", 1),
    ("ten_locks", "Ten Locks", "Open 10 jobs.", "opened", 10),
    ("chapter_open", "Chapter Open", "Open all six jobs of one chapter.", "chapter_best", 6),
    ("whole_wall", "Whole Wall", "Open all 36 lockers.", "opened", jobs.TOTAL),
    ("wires_down", "Lines Down", "Open 10 Tie Lines modules.", "lines", 10),
    ("right_symbols", "Right Stamps", "Open 10 Stamp Keys modules.", "keys", 10),
    ("steady_dials", "Steady Dials", "Open 8 Pressure Dials modules.", "dials", 8),
    ("lamp_reader", "Lamp Reader", "Open 8 Signal Lamps modules.", "lamps", 8),
    ("maze_runner", "Dry Feet", "Open 6 Plate Crossing modules.", "cross", 6),
    ("pim_pair", "Pim Pair", "Open 10 modules playing solo with Pim.", "solo_modules", 10),
    ("together", "Together", "Open a whole job from a two-player seat (a friend, or your own second screen).", "pair_jobs", 1),
    ("five_together", "Five Together", "Open five jobs from a two-player seat.", "pair_jobs", 5),
    ("endless_ten", "Endless Ten", "Open 10 Endless jobs.", "endless", 10),
    ("second_opinion", "Second Opinion", "Open all three hint steps on one module.", "rungs", 3),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def done_jobs(solved, bit=3):
    """Job ids whose every module has one of the bits in `bit` (1 solo, 2 two-player)."""
    out = []
    for job_id, mods in solved.items():
        n = len(jobs.kinds_of(job_id))
        if all(mods.get(str(i), 0) & bit for i in range(n)):
            out.append(job_id)
    return out


def facts(solved, rungs):
    done = done_jobs(solved)
    authored = [j for j in done if j in jobs.ORDER]
    chapters = [sum(1 for j in authored if jobs.chapter_of(j) == c) for c in range(len(jobs.CHAPTERS))]
    out = {"opened": len(authored), "chapter_best": max(chapters), "pair_jobs": len(done_jobs(solved, 2)),
           "endless": sum(1 for j in done if j.startswith("e:")), "solo_modules": 0,
           "rungs": max([n for mods in rungs.values() for n in mods.values()] + [0])}
    out.update({kind: 0 for kind in jobs.KINDS})
    for job_id, mods in solved.items():
        kinds = jobs.kinds_of(job_id)
        for i, bits in mods.items():
            out[kinds[int(i)]] += 1
            out["solo_modules"] += bits & 1
    return out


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
