"""Binary Bakery -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

Everything is worked out from the facts in the save, never stored separately, so a loaded save and a played one can never disagree. None is hidden, none
rewards speed or coming back, none needs luck, every one shows a number, and none can be lost."""

import orders

WANTED_SLIPS = 10
BOOK_HALF = 24
BOOK_FULL = 48
PRACTICE_WANTED = 20

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_bell", "First Bell", "Serve your first slip.", "served", 1),
    ("ten_slips", "Ten Slips", "Serve 10 different slips.", "served", 10),
    ("day_done", "Day Done", "Serve every slip in one chapter.", "chapter", 7),
    ("full_counter", "Full Counter", "Serve all 42 slips.", "served", orders.TOTAL),
    ("right_first", "Right First Time", "Serve %d different order slips on the first ring of the bell." % WANTED_SLIPS, "first_ring", WANTED_SLIPS),
    ("quick_hands", "Quick Hands", "Serve %d different order slips with the fewest flips." % WANTED_SLIPS, "quick", WANTED_SLIPS),
    ("book_half", "Bake Book Half", "Fill %d bakes in the Bake Book." % BOOK_HALF, "bakes", BOOK_HALF),
    ("book_full", "Bake Book Full", "Fill all %d bakes in the Bake Book." % BOOK_FULL, "bakes", BOOK_FULL),
    ("big_byte", "Big Byte", "Serve the slip for 255 buns.", "big", 1),
    ("carry", "Carry", "Serve a slip that tops up the warm drawer.", "add", 1),
    ("stuck_tray", "Stuck Tray", "Serve a slip with a broken tray.", "broken", 1),
    ("first_word", "First Word", "Serve your first letter cake.", "letter", 1),
    ("practice_twenty", "Practice Twenty", "Serve %d slips at the Practice Counter." % PRACTICE_WANTED, "practice", PRACTICE_WANTED),
    ("second_opinion", "Second Opinion", "Open all three hint steps on one slip.", "full_hint", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL = len(ACHIEVEMENTS)


def facts(served, first_ring, quick, bakes, practice, full_hint):
    """The numbers every achievement is read from."""
    known = [orders.BY_ID[oid] for oid in served if oid in orders.BY_ID]
    done = set(served)
    return {"served": len(known), "chapter": max((sum(1 for oid in c["ids"] if oid in done) for c in orders.CHAPTERS), default=0),
            "first_ring": len(first_ring), "quick": len(quick), "bakes": bakes, "practice": practice, "full_hint": 1 if full_hint else 0,
            "big": sum(1 for o in known if o.get("target") == 255), "add": sum(1 for o in known if o["kind"] == "add"),
            "broken": sum(1 for o in known if o["kind"] == "broken"), "letter": sum(1 for o in known if o["kind"] == "letter")}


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
