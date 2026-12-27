"""Airlock Sorter -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All are read from the facts in the save. None is hidden, none needs luck, every one shows a number and none can be lost. None asks for speed:
"On the Clock" counts the Slower speed, and everything else counts in Practice."""

import shifts

SHIFT_COUNT = shifts.TOTAL

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_parcel", "First Parcel", "Send your first parcel the right way.", "sorted", 1),
    ("hundred_parcels", "Hundred Parcels", "Send 100 parcels the right way.", "sorted", 100),
    ("first_patch", "First Patch", "Finish one shift.", "patches", 1),
    ("early_watch", "Early Watch", "Earn all four Early watch patches.", "early", 4),
    ("middle_watch", "Middle Watch", "Earn all four Middle watch patches.", "middle", 4),
    ("night_watch", "Night Watch", "Earn all four Night watch patches.", "night", 4),
    ("full_sleeve", "Full Sleeve", "Earn all twelve mission patches.", "patches", SHIFT_COUNT),
    ("clean_shift", "Nothing in the Net", "Finish a shift without a miss, at any speed or in Practice.", "stars", 1),
    ("six_stars", "Six Stars", "Put a star rim on six patches.", "stars", 6),
    ("all_stars", "Starry Sleeve", "Put a star rim on all twelve patches.", "stars", SHIFT_COUNT),
    ("on_the_clock", "On the Clock", "Finish a shift with a clock running for every parcel. Slower counts.", "timed", 1),
    ("steady_hands", "Steady Hands", "Send 10 parcels in a row the right way.", "best_streak", 10),
    ("drill_night", "Drill Night", "Send 50 parcels the right way in Practice.", "practice", 50),
    ("safety_net", "Back on Your Feet", "After a miss, send the next parcel the right way.", "recovered", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL = len(ACHIEVEMENTS)


def facts(patches, tally, best_streak):
    """The numbers every achievement is read from. `patches` is {shift id: {"star", "timed"}}."""
    known = [sid for sid in patches if sid in shifts.BY_ID]
    out = {"sorted": tally.get("sorted", 0), "practice": tally.get("practice", 0), "recovered": tally.get("recovered", 0),
           "patches": len(known), "stars": sum(1 for sid in known if patches[sid].get("star")),
           "timed": sum(1 for sid in known if patches[sid].get("timed")), "best_streak": best_streak}
    for watch in shifts.WATCHES:
        out[watch["id"]] = sum(1 for sid in known if shifts.BY_ID[sid]["watch"] == watch["id"])
    return out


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
    """The three-goals strip: the next achievements not yet earned."""
    return [a for a in view(values) if not a["earned"]][:count]


def summary(values):
    n = len(earned(values))
    return {"earned": n, "total": TOTAL, "text": "%d of %d achievements earned" % (n, TOTAL)}
