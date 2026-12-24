"""Anomaly Catalogue -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from what the game keeps, and everything they count only goes up, so none can be lost. None is timed, hidden or lucky."""

import rooms

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_entry", "First Entry", "File your first entry.", "entries", 1),
    ("ten_entries", "Ten Entries", "File 10 entries.", "entries", 10),
    ("fifty_entries", "Fifty Entries", "File 50 entries.", "entries", 50),
    ("full_catalogue", "Full Catalogue", "File all %d entries." % rooms.TOTAL, "entries", rooms.TOTAL),
    ("lobby_done", "Lobby Done", "Survey all four rooms of the Lobby.", "floor1", 4),
    ("canteen_done", "Canteen Done", "Survey all four rooms of the Canteen.", "floor2", 4),
    ("control_done", "Control Done", "Survey all four rooms of the Control floor.", "floor3", 4),
    ("dormitory_done", "Dormitory Done", "Survey all four rooms of the Dormitory.", "floor4", 4),
    ("greenhouse_done", "Greenhouse Done", "Survey all four rooms of the Greenhouse.", "floor5", 4),
    ("sublevel_done", "The Sublevel", "Survey all four rooms of The Sublevel.", "floor6", 4),
    ("seven_kinds", "Seven Kinds", "File at least one entry of each of the seven kinds.", "kinds", 7),
    ("sharp_eyes", "Sharp Eyes", "Survey a whole room without opening a hint in it.", "sharp", 1),
    ("lens_out", "Lens Out", "Use Look closer 10 times.", "lens", 10),
    ("floor_walker", "Floor Walker", "File an entry on all six floors.", "floors", 6),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def facts(entries, kinds, surveyed, hinted, lens, floors):
    """surveyed: room ids; hinted: room ids; kinds and floors: sets."""
    out = {"entries": entries, "kinds": len(kinds), "lens": lens, "floors": len(floors),
           "sharp": sum(1 for rid in surveyed if rid not in hinted), "surveyed": len(surveyed)}
    for floor in rooms.FLOOR_NAMES:
        out["floor%d" % floor] = sum(1 for rid in surveyed if rooms.BY_ID[rid]["floor"] == floor)
    return out


def earned(fact_values):
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if fact_values.get(fact, 0) >= need]


def view(fact_values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(fact_values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def summary(fact_values):
    n = len(earned(fact_values))
    return {"earned": n, "total": TOTAL_ACHIEVEMENTS, "text": "%d of %d achievements earned" % (n, TOTAL_ACHIEVEMENTS)}


def next_goals(fact_values, count=3):
    """The three-goals strip: the achievements not yet earned, the nearest first (ties in manifest order)."""
    open_ones = [a for a in view(fact_values) if not a["earned"]]
    open_ones.sort(key=lambda a: -a["have"] / a["need"])
    return open_ones[:count]
