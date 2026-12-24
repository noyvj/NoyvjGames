"""Glitch Hunter -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from facts the game keeps (the log, clean ways out, decoys signed off), never stored on their own. Everything they count
only goes up. None is timed, hidden or lucky."""

import rooms
import rules

PAR_WANTED = 5

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_crack", "First Crack", "Log your first glitch.", "found", 1),
    ("ten_cracks", "Ten Cracks", "Log 10 glitches.", "found", 10),
    ("chapter_broken", "Chapter Broken", "Log every glitch in one chapter.", "chapter", 1),
    ("half_the_wall", "Half the Wall", "Know 3 quirks on the Defect Wall.", "quirks", 3),
    ("whole_wall", "Whole Defect Wall", "Know all 6 quirks.", "quirks", 6),
    ("all_faults", "Fifty-Six Faults", "Log all %d glitches." % rooms.TOTAL_GLITCHES, "found", rooms.TOTAL_GLITCHES),
    ("clean_bill", "Clean Bill", "Sign off the %d rooms with nothing wrong in them." % len(rooms.DECOYS), "checked", len(rooms.DECOYS)),
    ("by_the_book", "By The Book", "Leave 10 rooms by the exit without breaking a rule.", "left", 10),
    ("one_move_wonder", "One Move Wonder", "Log %d glitches in the fewest moves possible, or better." % PAR_WANTED, "par", PAR_WANTED),
    ("two_for_one", "Two for One", "Log two glitches from one room.", "two", 1),
    ("rewind_habit", "Rewind Habit", "Reset a room 10 times after finding something in it.", "resets", 10),
    ("free_poke", "Free Poke", "Log a new glitch in Free Poke mode.", "poke", 1),
    ("second_opinion", "Second Opinion", "Open all three hint steps in one room.", "rungs", 3),
    ("original_build", "The Original Build", "Log every glitch in the last room.", "finale",
     len(rooms.BY_ID[rooms.FINALE].data["glitches"])),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def quirks_known(found):
    return {rooms.family(rooms.glitch(rid, event)) for rid, pages in found.items() for event in pages}


def par_finds(found):
    return sum(1 for rid, pages in found.items() for event, moves in pages.items() if len(moves) <= len(rooms.glitch(rid, event)["route"]))


def facts(state):
    found = state.found
    whole = sum(1 for c in range(len(rooms.CHAPTERS))
                if all(set(g["id"] for g in r.data["glitches"]) <= set(found.get(r.id, {})) for r in rooms.in_chapter(c)))
    return {"found": sum(len(p) for p in found.values()), "chapter": whole, "quirks": len(quirks_known(found)), "checked": len(state.checked),
            "left": len(state.left), "par": par_finds(found), "two": sum(1 for p in found.values() if len(p) >= 2),
            "resets": state.resets, "poke": 1 if state.poke_found else 0, "rungs": max(list(state.rungs.values()) + [0]),
            "finale": len(found.get(rooms.FINALE, {}))}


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
    return {"earned": n, "total": TOTAL_ACHIEVEMENTS, "text": "%d of %d achievements earned" % (n, TOTAL_ACHIEVEMENTS)}


def next_goals(values, count=3):
    """The three-goals strip: the achievements not yet earned, the nearest first (ties in manifest order)."""
    open_ones = [a for a in view(values) if not a["earned"]]
    open_ones.sort(key=lambda a: -a["have"] / a["need"])
    return open_ones[:count]


assert rules.EVENTS
