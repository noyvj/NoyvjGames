"""Zero-G Shift -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

Everything is computed from the bays the player has cleared and from four small facts the game keeps (the longest slide seen, a crate went through a
hatch, a Step back after a dead end, the bays cleared in exactly par with no hint), never stored separately, so a loaded save and a played one can never
disagree. Every one can be earned on every difficulty, none is hidden, none rewards time or how often you come back, none needs luck, and every one shows
a number."""

import bays
import progress

TOTAL = len(bays.ALL_BAYS)
SLIDE_NEEDED = 8

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_delivery", "First Delivery", "Deliver your first bay.", "cleared", 1),
    ("ten_bays", "Ten Bays", "Deliver 10 bays.", "cleared", 10),
    ("twenty_four_bays", "Twenty-Four Bays", "Deliver 24 bays.", "cleared", 24),
    ("all_forty_eight", "All Forty-Eight", "Deliver every bay.", "cleared", TOTAL),
    ("deck_done", "Deck Done", "Deliver every bay of one deck.", "decks", 1),
    ("four_decks", "Four Decks", "Deliver every bay of four decks.", "decks", 4),
    ("at_par", "At Par", "Dock 5 bays at par.", "par", 5),
    ("par_hand", "Par Hand", "Dock 20 bays at par.", "par", 20),
    ("perfect_hold", "Perfect Hold", "Dock every bay of one deck at par.", "perfect", 1),
    ("long_slide", "Long Slide", "Make a single slide of %d cells or more." % SLIDE_NEEDED, "long", SLIDE_NEEDED),
    ("doorkeeper", "Doorkeeper", "Clear a bay with an airlock door.", "doors", 1),
    ("hatch_runner", "Hatch Runner", "Slide a crate through a hatch.", "hatch", 1),
    ("back_out", "Back Out", "Step back after a move that left a bay impossible to clear.", "back_out", 1),
    ("nothing_wasted", "Nothing Wasted", "Clear a bay in exactly par without asking for a hint.", "pure", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def facts(cleared, extra, pure):
    """The numbers every achievement is read from: `cleared` is bay id -> fewest moves, `extra` the game's small facts, `pure` a set of bay ids."""
    return {
        "cleared": len(cleared), "par": progress.par_medals(cleared), "decks": progress.decks_done(cleared), "perfect": progress.decks_par_perfect(cleared),
        "long": extra.get("long", 0), "hatch": extra.get("hatch", 0), "back_out": extra.get("back_out", 0), "pure": len(pure),
        "doors": sum(1 for bid in cleared if bid in bays.BY_ID and bays.BY_ID[bid].door),
    }


def earned(fact_values):
    """The ids earned right now, in manifest order."""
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
