"""Teach the Machine -- the goals queue behind the always-visible "three goals" strip (shared/goals-panel.js shows the first three that
are not done, in any order the player likes). Every goal reads something the game already measures and shows: lessons cleared (per shelf
and in all), failures explained, notebook kinds found and Train presses. Nothing here is timed, random or hidden, and a goal that is done
stays done (the numbers only ever go up).

The queue lists the goals still to do first, one kind after another in a fixed rhythm (the next shelf to open, the next failures-explained
step, the shelf in hand, the notebook and lesson totals, the next Train step), then the finished ones, so the three on show are a mix.
"""

import lessons

WHY_STEPS = (5, 25, 100)
TRAIN_STEPS = (25, 100, 300)
CLEAR_STEPS = (10, 25)


def _goal(gid, label, current, target, reward=""):
    out = {"id": gid, "label": label, "current": min(current, target), "target": target, "done": current >= target}
    if reward:
        out["reward"] = reward
    return out


def queue(cleared, whys, notebook, trains, fair_on=True):
    """The whole ordered queue (dicts: id, label, current, target, done, reward?). `fair_on` False leaves the Fair Treatment shelf out."""
    shelves = [s for s in range(len(lessons.SHELVES)) if fair_on or s != lessons.FAIR_SHELF]
    total = sum(len(lessons.SHELVES[s]["lessons"]) for s in shelves)
    unlock, finish = [], []
    for s in shelves:
        shelf = lessons.SHELVES[s]
        if s > 0 and lessons.shelf_open(cleared, s - 1):
            need = lessons.shelf_need(s)
            unlock.append(_goal("open-" + shelf["id"], "Clear %d lessons on %s" % (need, lessons.SHELVES[s - 1]["name"]),
                                lessons.shelf_done(cleared, s - 1), need, "Opens " + shelf["name"]))
        if lessons.shelf_open(cleared, s):
            finish.append(_goal("finish-" + shelf["id"], "Clear all %d on %s" % (len(shelf["lessons"]), shelf["name"]),
                                lessons.shelf_done(cleared, s), len(shelf["lessons"])))
    count = sum(1 for s in shelves for les in lessons.SHELVES[s]["lessons"] if les["id"] in cleared)
    why_goals = [_goal("whys-%d" % n, "Explain %d wrong answers with a Why" % n, whys, n) for n in WHY_STEPS]
    book = [_goal("notebook", "Find all 5 kinds of mistake for the Failure Notebook", notebook, 5)]
    book += [_goal("cleared-%d" % n, "Clear %d lessons" % n, count, n) for n in CLEAR_STEPS if n < total]
    book.append(_goal("cleared-all", "Clear all %d lessons" % total, count, total))
    train_goals = [_goal("trains-%d" % n, "Train Pip %d times" % n, trains, n) for n in TRAIN_STEPS]
    lists = [unlock, why_goals, finish, book, train_goals]
    todo = [[g for g in lst if not g["done"]] for lst in lists]
    done = [g for lst in lists for g in lst if g["done"]]
    out = []
    for rank in range(max(len(t) for t in todo)):
        for t in todo:
            if rank < len(t):
                out.append(t[rank])
    return out + done
