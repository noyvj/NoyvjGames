"""Orbital Postmaster -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All are read from the facts in the save. None is hidden, none needs luck or speed, every one shows a number and none can be lost."""

import network
import rounds

TOTAL_ROUNDS = len(rounds.ROUNDS)
STATIONS = len(network.IDS)

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_delivery", "Signed For", "Deliver your first round.", "rounds", 1),
    ("six_rounds", "Regular Run", "Deliver six rounds.", "rounds", 6),
    ("every_sector", "Every Sector", "Deliver a round in all six sectors.", "sectors", 6),
    ("home_ring", "Home Ring Cleared", "Deliver all six rounds of Home Ring.", "home_ring", 6),
    ("second_post", "Second Post", "Deliver a round after a launch of it went wrong.", "second", 1),
    ("thrifty_one", "Waste Nothing", "Earn a Thrifty seal: deliver a round on the fewest fuel.", "thrifty", 1),
    ("thrifty_ten", "Careful Tank", "Earn ten Thrifty seals.", "thrifty", 10),
    ("own_route", "Own Route", "Earn ten Unaided seals: no suggestion used.", "unaided", 10),
    ("half_register", "Getting to Know People", "Enter 12 stations in the Station Register.", "stations", 12),
    ("full_register", "Knows Everybody", "Enter all 24 stations in the Station Register.", "stations", STATIONS),
    ("full_album", "Full Album", "Collect all 36 postmarks.", "rounds", TOTAL_ROUNDS),
    ("gold_album", "Gilded Album", "Hold both seals on all 36 rounds.", "both", TOTAL_ROUNDS),
    ("night_one", "Night Shift", "Deliver a Night Post round.", "night", 1),
    ("night_ten", "Lamp Left On", "Deliver ten Night Post rounds.", "night", 10),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL = len(ACHIEVEMENTS)


def facts(done, met, night_count, second):
    known = [rid for rid in done if rid.startswith("r")]
    return {"rounds": len(known), "sectors": len({rid[:2] for rid in known}), "home_ring": sum(1 for r in known if r.startswith("r1-")),
            "second": 1 if second else 0, "thrifty": sum(1 for r in known if done[r].get("thrifty")),
            "unaided": sum(1 for r in known if done[r].get("unaided")),
            "both": sum(1 for r in known if done[r].get("thrifty") and done[r].get("unaided")), "stations": len(met), "night": night_count}


def earned(values):
    """The ids earned right now, in manifest order."""
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if values.get(fact, 0) >= need]


def view(values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def next_goals(values, count=3):
    return [a for a in view(values) if not a["earned"]][:count]


def summary(values):
    n = len(earned(values))
    return {"earned": n, "total": TOTAL, "text": "%d of %d achievements earned" % (n, TOTAL)}
