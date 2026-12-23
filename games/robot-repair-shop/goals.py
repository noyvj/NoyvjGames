"""The three-goals strip: the next three goals not yet done, from a fixed list, in any order, each with a bar. Every goal is a number you can
already see on the page, so playing always counts toward something visible. Nothing is timed and nothing can be missed."""

import robots


def _shelf(k):
    return lambda shop: robots.shelf_fixed(shop.fixed, k)


def _shelf_goal(k):
    shelf = robots.SHELVES[k]
    return ("shelf%d" % (k + 1), "Shelf %d" % (k + 1), "Mend all %d of %s" % (len(shelf["robots"]), shelf["name"]), _shelf(k), len(shelf["robots"]))


TOTAL = len(robots.ALL_ROBOTS)

GOALS = (
    ("first", "First repair", "Mend your first robot", lambda s: len(s.fixed), 1),
    ("gift", "A first gift", "Let a friend in at the door", lambda s: len(s.gifts), 1),
    _shelf_goal(0),
    ("fixed-10", "Ten friends", "Mend 10 robots", lambda s: len(s.fixed), 10),
    ("tags-3", "Careful listener", "Earn 3 few-probe tags", lambda s: len(s.tags), 3),
    _shelf_goal(1),
    ("gifts-10", "A full shelf", "Collect 10 gifts", lambda s: len(s.gifts), 10),
    _shelf_goal(2),
    ("fixed-25", "Twenty-five friends", "Mend 25 robots", lambda s: len(s.fixed), 25),
    _shelf_goal(3),
    ("tags-10", "Few words needed", "Earn 10 few-probe tags", lambda s: len(s.tags), 10),
    _shelf_goal(4),
    _shelf_goal(5),
    ("fixed-all", "Every robot", "Mend all %d robots" % TOTAL, lambda s: len(s.fixed), TOTAL),
    ("gifts-all", "Every gift", "Collect all %d gifts" % TOTAL, lambda s: len(s.gifts), TOTAL),
)


def all_goals(shop):
    out = []
    for gid, label, description, have, need in GOALS:
        n = min(have(shop), need)
        out.append({"id": gid, "label": label, "description": description, "have": n, "need": need, "done": n >= need})
    return out


def next_goals(shop, count=3):
    return [g for g in all_goals(shop) if not g["done"]][:count]
