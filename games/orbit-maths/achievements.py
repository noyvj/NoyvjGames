"""Orbit Maths -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save), and the three
goals: the first three not yet earned, in any order, each with a bar.

Everything is computed from the player's marks, never stored separately, so a loaded save and a played one can never disagree. Every one can be earned on
Normal, none is hidden, none rewards time or how often you come back, none needs luck, and every one shows a number. None can be lost. "First try" counts
checklist, Real figures and practice sheets alike, so it can always be earned however a first pass went."""

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_tick", "First Tick", "Tick your first checklist item.", "ticked", 1),
    ("ten_ticks", "Ten Ticks", "Tick 10 checklist items.", "ticked", 10),
    ("stage_lit", "Stage Lit", "Finish a whole stage.", "best_stage", 8),
    ("rocket_standing", "Rocket Standing", "Light at least half of every part of Heron.", "half_stages", 5),
    ("all_forty", "All Forty", "Tick all forty checklist items.", "ticked", 40),
    ("first_try", "First Try", "Answer 10 sheets right the first time.", "first", 10),
    ("thirty_firsts", "Thirty First Tries", "Answer 30 sheets right the first time.", "first", 30),
    ("notebook_half", "Notebook Half", "Fill 10 Notebook pages.", "pages", 10),
    ("notebook_full", "Notebook Full", "Fill all 20 Notebook pages.", "pages", 20),
    ("real_three", "Real Figures", "Tick 3 Real figures sheets.", "real", 3),
    ("real_all", "Whole Real Set", "Tick all 12 Real figures sheets.", "real", 12),
    ("practice_twenty", "Practice Twenty", "Solve 20 practice sheets.", "practice", 20),
    ("launch", "Launch", "Watch Heron launch.", "launched", 1),
    ("second_opinion", "Second Opinion", "Open all three hint steps on one sheet.", "answers_seen", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL = len(ACHIEVEMENTS)


def view(facts):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(facts.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def earned(facts):
    """The ids earned right now, in manifest order."""
    return [a["id"] for a in view(facts) if a["earned"]]


def next_goals(facts, count=3):
    return [a for a in view(facts) if not a["earned"]][:count]


def summary(facts):
    n = len(earned(facts))
    return {"earned": n, "total": TOTAL, "text": "%d of %d achievements earned" % (n, TOTAL)}
