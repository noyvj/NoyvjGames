"""The 14 achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All of them are computed from collected facts (scenes seen, endings reached, events compared, cards read, rewinds, hints), never stored on their own.
None is timed, hidden, lucky or losable."""

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_day", "First Day", "Get through one day in any thread.", "days", 1),
    ("one_week", "One Week", "Finish one person's week.", "weeks", 1),
    ("two_sides", "Two Sides", "Finish the week as two different people.", "weeks", 2),
    ("three_sides", "Three Sides", "Finish the week as Ilse, Dev and Rosa.", "weeks", 3),
    ("the_council", "The Council", "Sit through the whole Council meeting.", "council", 1),
    ("every_ending", "Every Ending", "Reach all 12 endings.", "endings", 12),
    ("same_moment", "Same Moment", "Compare one moment from two sides.", "compared", 1),
    ("ten_moments", "Ten Moments", "Compare all 10 fixed moments.", "compared", 10),
    ("thirty_versions", "Thirty Versions", "See all 30 versions of the fixed moments.", "versions", 30),
    ("notebook_half", "Half a Notebook", "Fill 12 Notebook entries.", "notes", 12),
    ("notebook_full", "Full Notebook", "Fill all 24 Notebook entries.", "notes", 24),
    ("fact_finder", "Fact Finder", "Read 20 fact cards.", "cards", 20),
    ("back_up", "Back Up", "Rewind 5 times.", "rewinds", 5),
    ("second_opinion", "Second Opinion", "Open all three hint steps on one scene.", "opinions", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def earned(facts):
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if facts.get(fact, 0) >= need]


def view(facts):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(facts.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def summary(facts):
    n = len(earned(facts))
    return {"earned": n, "total": TOTAL_ACHIEVEMENTS, "text": "%d of %d achievements earned" % (n, TOTAL_ACHIEVEMENTS)}


def next_goals(facts, count=3):
    """The three-goals strip: the unearned achievements nearest to done."""
    open_ones = [a for a in view(facts) if not a["earned"]]
    open_ones.sort(key=lambda a: -a["have"] / a["need"])
    return open_ones[:count]
