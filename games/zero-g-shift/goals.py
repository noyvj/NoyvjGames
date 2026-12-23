"""Zero-G Shift -- the three-goals strip: the next three goals not yet done, from a fixed list, in any order, each with a bar. Every goal is a number the
player can already see on the page (bays delivered, par medals, decks done), so playing always counts toward something visible. Pure functions of the
cleared bays; nothing is timed and nothing can be missed."""

import bays
import progress

TOTAL = len(bays.ALL_BAYS)


def _deck_goal(index, label):
    deck = bays.DECK_LIST[index]
    return ("deck%d" % (index + 1), label, "Deliver all %d bays of %s" % (len(deck["bays"]), deck["name"]),
            lambda cleared: progress.deck_cleared(cleared, index), len(deck["bays"]))


# (id, label, description, have(cleared), need): the order is the order they come up in.
GOALS = (
    ("first", "First delivery", "Deliver your first bay", lambda cleared: len(cleared), 1),
    _deck_goal(0, "Finish Cargo Floor"),
    ("bays-10", "Ten bays", "Deliver 10 bays", lambda cleared: len(cleared), 10),
    ("par-5", "Five par medals", "Dock 5 bays at par", progress.par_medals, 5),
    _deck_goal(1, "Finish Crates"),
    _deck_goal(2, "Finish Posts and Pads"),
    ("bays-24", "Twenty-four bays", "Deliver 24 bays", lambda cleared: len(cleared), 24),
    _deck_goal(3, "Finish Hatches"),
    ("par-20", "Twenty par medals", "Dock 20 bays at par", progress.par_medals, 20),
    _deck_goal(4, "Finish Bumpers and Doors"),
    _deck_goal(5, "Finish The Long Hold"),
    ("bays-all", "Every bay", "Deliver all %d bays" % TOTAL, lambda cleared: len(cleared), TOTAL),
    ("perfect", "A perfect hold", "Dock every bay of one deck at par", progress.decks_par_perfect, 1),
    ("par-all", "Every par medal", "Dock all %d bays at par" % TOTAL, progress.par_medals, TOTAL),
)
GOAL_IDS = tuple(g[0] for g in GOALS)


def all_goals(cleared):
    out = []
    for gid, label, description, have, need in GOALS:
        n = min(have(cleared), need)
        out.append({"id": gid, "label": label, "description": description, "have": n, "need": need, "done": n >= need})
    return out


def next_goals(cleared, count=3):
    """The first `count` goals not yet done, in list order. They can be worked on in any order."""
    return [g for g in all_goals(cleared) if not g["done"]][:count]


def summary(cleared):
    goals = all_goals(cleared)
    return {"done": sum(1 for g in goals if g["done"]), "total": len(goals)}
