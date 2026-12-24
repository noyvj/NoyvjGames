"""Space Museum -- achievements (the hub-wide framework: `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from facts the game keeps (jobs done, signs, cards, what has ever been on display). None is timed, hidden, lucky or losable, and each
can be earned on every difficulty. Only the three about other games (Many Games, New Arrivals, Donor) need achievements from elsewhere."""

import rooms

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_plinth", "First Plinth", "Set one object in any room.", "placed", 1),
    ("lamp_on", "Lamp On", "Light one room's lamp.", "lit", 1),
    ("half_rings", "Half the Rings", "Light six lamps.", "lit", 6),
    ("floor_plan", "Whole Floor Plan", "Light all twelve lamps.", "lit", len(rooms.ORDER)),
    ("arranged", "Arranged", "Meet 12 arrangements.", "arranged", 12),
    ("all_thirty_six", "All Thirty-Six", "Meet all 36 briefs and arrangements.", "jobs", len(rooms.ORDER) * 3),
    ("forty_finds", "Forty Finds", "Receive all 40 museum finds.", "finds", 40),
    ("well_labelled", "Well Labelled", "Hang a sign in every room.", "signs", len(rooms.ORDER)),
    ("many_games", "Many Games", "Have objects from 10 different games on display at once.", "games", 10),
    ("every_theme", "Every Theme", "Have all eight themes on display at once.", "themes", 8),
    ("new_arrivals", "New Arrivals", "Set out an object that came from another game.", "site", 1),
    ("donor", "Donor", "Hold 50 objects from other games.", "donations", 50),
    ("second_opinion", "Second Opinion", "Open all three suggestion steps on one brief or arrangement.", "opinion", 1),
    ("closing_time", "Closing Time", "Every lamp lit and a card on every case.", "closing", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL = len(ACHIEVEMENTS)


def facts(state):
    done = state.done
    lit = sum(1 for j in done if j.endswith(".b"))
    return {"placed": int(state.marks.get("placed", False)), "lit": lit, "arranged": len(done) - lit, "jobs": len(done),
            "finds": len(state.find_ids()), "signs": len(state.signs), "games": state.marks.get("games", 0),
            "themes": state.marks.get("themes", 0), "site": int(state.marks.get("site", False)), "donations": len(state.seen),
            "opinion": int(state.marks.get("opinion", False)),
            "closing": int(lit == len(rooms.ORDER) and len(state.cards) == len(rooms.CASE_SLOTS))}


def earned(values):
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if values.get(fact, 0) >= need]


def view(values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def summary(values):
    n = len(earned(values))
    return {"earned": n, "total": TOTAL, "text": "%d of %d achievements earned" % (n, TOTAL)}
