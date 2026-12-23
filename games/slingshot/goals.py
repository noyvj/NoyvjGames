"""Slingshot -- the goals queue behind the always-visible "three goals" strip (shared/goals-panel.js shows the first three that are not done).

Every goal reads something the game already measures and shows: missions finished per chapter and in all, flights flown, fuel saved. Nothing here is
timed, random or hidden, and a goal that is done stays done (every number only goes up). The queue lists goals still to do first, one category after
another in a fixed rhythm (the next chapter to get through, the next flight count, the chapter in hand, the next fuel total), then the finished ones, so
the three on show are a mix. The chapters are only a suggested order: every mission is open from the start, so no goal "unlocks" anything.
"""

import missions

FLIGHT_STEPS = (10, 50, 200, 500)
FUEL_STEPS = (5, 25, 100)
TOTAL_STEPS = (10, 20)


def _goal(gid, label, current, target, reward=""):
    out = {"id": gid, "label": label, "current": min(current, target), "target": target, "done": current >= target}
    if reward:
        out["reward"] = reward
    return out


def queue(reached, tally):
    """The whole ordered queue (a list of dicts: id, label, current, target, done, reward?) for the reached set and the tally of flights."""
    total = len(missions.ORDER)
    saved = sum(max(0.0, missions.BY_ID[k]["budget"] - v["fuel"]) for k, v in reached.items())
    chapters, finish = [], []
    for i, ch in enumerate(missions.CHAPTERS):
        size = len(ch["missions"])
        chapters.append(_goal("some-" + str(ch["id"]), "Finish %d missions in %s" % (missions.OPEN_AT, ch["name"]), missions.chapter_done(reached, i), min(missions.OPEN_AT, size)))
        finish.append(_goal("all-" + str(ch["id"]), "Finish all %d in %s" % (size, ch["name"]), missions.chapter_done(reached, i), size))
    flights = [_goal("flights-%d" % n, "Fly %d plans" % n, tally.get("flights", 0), n) for n in FLIGHT_STEPS]
    fuel = [_goal("fuel-%d" % n, "Save %d km/s of fuel in all" % n, int(saved), n) for n in FUEL_STEPS]
    found = [_goal("done-%d" % n, "Finish %d missions" % n, len(reached), n) for n in TOTAL_STEPS if n < total]
    found.append(_goal("done-%d" % total, "Finish all %d missions" % total, len(reached), total))
    lists = [chapters, flights, finish, found, fuel]
    todo = [[g for g in lst if not g["done"]] for lst in lists]
    done = [g for lst in lists for g in lst if g["done"]]
    out = []
    for rank in range(max(len(t) for t in todo)):
        for t in todo:
            if rank < len(t):
                out.append(t[rank])
    return out + done
