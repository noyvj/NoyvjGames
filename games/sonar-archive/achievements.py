"""Sonar Archive -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All are read from the facts in the save. None is hidden, none needs luck or speed, every one shows a number and none can be lost."""

import species
import waters

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_echo", "First Echo", "File your first chart.", "charts", 1),
    ("six_files", "Six Files Deep", "File six charts.", "charts", 6),
    ("deep_diver", "Every Depth", "File a chart in all six zones.", "zones", 6),
    ("half_archive", "Half an Archive", "Record 18 catalogue entries.", "entries", 18),
    ("living_things", "Living Things", "Record all 24 creatures.", "creatures", species.CREATURES),
    ("lost_vessels", "Lost Vessels", "Record all 12 wrecks.", "wrecks", species.WRECKS),
    ("full_archive", "Full Archive", "Record all 36 catalogue entries.", "entries", species.TOTAL),
    ("all_charts", "Whole Sea", "File all 36 charts.", "charts", waters.TOTAL),
    ("silent_one", "Silent Running", "Earn a Silent star: file a chart with no ping of your own.", "silent", 1),
    ("silent_ten", "Very Quiet Ship", "Earn ten Silent stars.", "silent", 10),
    ("own_ear", "Own Ear", "Earn ten Unaided stars: no suggestion and no check.", "unaided", 10),
    ("trench_lamp", "Trench Lamp", "File all six charts of The Trench.", "trench", 6),
    ("drifter", "Drifter", "File a Drift chart.", "drift", 1),
    ("bright_water", "Bright Water", "Hold both stars on all 36 charts.", "both", waters.TOTAL),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL = len(ACHIEVEMENTS)


def facts(filed, drift_count, entries):
    """`filed` is {chart id: {"silent", "unaided"}}; `entries` is the set of species ids in the catalogue."""
    known = [cid for cid in filed if cid in waters.CAMPAIGN]
    return {"charts": len(known), "zones": len({cid[:2] for cid in known}), "entries": len(entries),
            "creatures": sum(1 for s in entries if species.BY_ID[s]["kind"] == "creature"),
            "wrecks": sum(1 for s in entries if species.BY_ID[s]["kind"] == "wreck"),
            "silent": sum(1 for c in known if filed[c].get("silent")), "unaided": sum(1 for c in known if filed[c].get("unaided")),
            "both": sum(1 for c in known if filed[c].get("silent") and filed[c].get("unaided")),
            "trench": sum(1 for c in known if c.startswith("c6-")), "drift": drift_count}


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
