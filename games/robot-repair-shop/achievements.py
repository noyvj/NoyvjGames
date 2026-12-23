"""Robot Repair Shop -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

Everything is computed from what the shop already remembers (the mended robots, the visitors and gifts, the clean first runs and few-probe tags),
so a loaded save and a played one can never disagree. Every one can be earned on every difficulty, none is hidden, none rewards time or how often
you come back, none needs luck, and every one shows a number."""

import robots

TOTAL = len(robots.ALL_ROBOTS)
CHAINS = len(robots.SHELVES[4]["robots"])

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_repair", "First Repair", "Mend your first robot.", "fixed", 1),
    ("ten_repaired", "Ten Repaired", "Mend 10 robots.", "fixed", 10),
    ("twenty_five_repaired", "Twenty-Five Repaired", "Mend 25 robots.", "fixed", 25),
    ("all_repaired", "All Thirty-Six", "Mend every robot.", "fixed", TOTAL),
    ("first_visit", "First Friend Visit", "Have a friend come to the door.", "visits", 1),
    ("ten_gifts", "Ten Gifts", "Collect 10 gifts.", "gifts", 10),
    ("all_gifts", "All Gifts", "Collect every gift.", "gifts", TOTAL),
    ("shelf_done", "Shelf Done", "Mend every robot on one shelf.", "shelves", 1),
    ("three_shelves", "Three Shelves", "Mend every robot on three shelves.", "shelves", 3),
    ("right_first_time", "Right First Time", "Mend a robot on your first run of the Test Rig.", "clean", 1),
    ("few_probes", "Few Probes", "Earn 10 few-probe tags.", "tags", 10),
    ("inverted", "Inverted", "Mend a robot that needs the inverter.", "mirror", 1),
    ("bypassed", "Bypass", "Mend a robot with a stuck wire.", "stuck", 1),
    ("chain_gang", "Chain Gang", "Mend every chained pair.", "chains", CHAINS),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def _needs(rid, fault):
    return any(fault in bay.faults for bay in robots.BY_ID[rid].bays)


def facts(shop):
    fixed = shop.fixed
    return {
        "fixed": len(fixed), "gifts": len(shop.gifts), "visits": len(shop.gifts) + len(shop.door), "clean": len(shop.clean), "tags": len(shop.tags),
        "shelves": sum(1 for k, s in enumerate(robots.SHELVES) if robots.shelf_fixed(fixed, k) == len(s["robots"])),
        "mirror": sum(1 for r in fixed if _needs(r, "mirror")), "stuck": sum(1 for r in fixed if _needs(r, "stuck")),
        "chains": sum(1 for r in fixed if robots.BY_ID[r].chain),
    }


def earned(values):
    """The ids earned right now, in manifest order."""
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if values.get(fact, 0) >= need]


def view(values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def summary(values):
    n = len(earned(values))
    return {"earned": n, "total": TOTAL_ACHIEVEMENTS, "text": "%d of %d achievements earned" % (n, TOTAL_ACHIEVEMENTS)}
