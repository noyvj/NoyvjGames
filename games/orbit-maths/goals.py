"""Orbit Maths -- the three-goals strip: the first three goals not yet done, from a fixed list, in any order, each with a bar. Every goal is a number the
player can see. Pure functions of the facts."""

# (id, label, description, fact, need)
GOALS = (
    ("first", "First tick", "Tick your first item", "ticked", 1),
    ("ten", "Ten ticks", "Tick 10 items", "ticked", 10),
    ("stage", "Stage lit", "Finish a whole stage", "best_stage", 8),
    ("first_tries", "First tries", "Answer 10 items right first time", "first", 10),
    ("notebook_half", "Notebook half", "Fill 10 notebook pages", "pages", 10),
    ("rocket", "Rocket standing", "Finish every stage", "stages_lit", 5),
    ("notebook_full", "Notebook full", "Fill all 20 notebook pages", "pages", 20),
    ("all", "All items", "Tick every checklist item", "ticked", 40),
    ("practice", "Practice", "Solve 20 practice sheets", "practice", 20),
    ("launch", "Launch", "Watch Heron launch", "launched", 1),
)


def all_goals(facts):
    out = []
    for gid, label, description, fact, need in GOALS:
        n = min(facts.get(fact, 0), need)
        out.append({"id": gid, "label": label, "description": description, "have": n, "need": need, "done": n >= need})
    return out


def next_goals(facts, count=3):
    return [g for g in all_goals(facts) if not g["done"]][:count]
