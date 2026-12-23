"""Certification crate (GF-27): a prestige reward for every certified farm. You choose one of three prizes that are shown
before you open it, so nothing is luck: the cosmetics come in a fixed order, the two small perks are repeatable, and each
crate offers the next two cosmetics you do not own yet. The shelf (the cosmetics) survives every handover.
Part of the split of the old single-file game.py: see "File map" in games/herd/CLAUDE.md.
"""

import herd_runstate as runstate

CRATE_PRIZES = {
    "blue_ribbon": {"label": "Blue Ribbon", "glyph": "\U0001F397", "kind": "cosmetic", "hint": "A ribbon for the pasture gate. Looks only."},
    "county_medal": {"label": "County Medal", "glyph": "\U0001F3C5", "kind": "cosmetic", "hint": "Hangs in the farmhouse window. Looks only."},
    "brass_cowbell": {"label": "Brass Cowbell", "glyph": "\U0001F514", "kind": "cosmetic", "hint": "The lead cow wears it. Looks only."},
    "prize_sunflower": {"label": "Prize Sunflower", "glyph": "\U0001F33B", "kind": "cosmetic", "hint": "Grows by the barn door. Looks only."},
    "seed_funds": {"label": "Seed funds", "glyph": "\U0001F4B0", "kind": "perk", "hint": "+40 funds right now. Can be chosen again."},
    "spare_feed": {"label": "Spare feed", "glyph": "\U0001F33E", "kind": "perk", "hint": "+1 Feed Additives unit on this farm. Can be chosen again."},
}
COSMETIC_ORDER = ["blue_ribbon", "county_medal", "brass_cowbell", "prize_sunflower"]
PERK_ORDER = ["seed_funds", "spare_feed"]
SEED_FUNDS = 40


def crate_ready():
    """A certified farm that has not taken its crate yet (never in the practice sandbox)."""
    return runstate.farm.certified and not runstate.farm.crate_taken and not runstate.sandbox_active


def crate_offer():
    """The prizes in the crate, in order: the next two cosmetics not on the shelf, then one perk (they alternate crate
    by crate); a perk fills any empty slot once the shelf is complete. Shown before opening."""
    unowned = [p for p in COSMETIC_ORDER if p not in runstate.crate_shelf]
    offer = unowned[:2]
    perk = PERK_ORDER[runstate.crates_opened % len(PERK_ORDER)]
    offer.append(perk)
    for other in PERK_ORDER:
        if len(offer) < 3 and other not in offer:
            offer.append(other)
    return offer


def open_crate(prize_id):
    """Takes one of the offered prizes. Returns the prize label, or None when no crate can be opened or the prize
    is not in the crate."""
    if not crate_ready() or prize_id not in crate_offer():
        return None
    prize = CRATE_PRIZES[prize_id]
    if prize["kind"] == "cosmetic":
        runstate.crate_shelf.append(prize_id)
    elif prize_id == "seed_funds":
        runstate.farm.funds += SEED_FUNDS
        runstate.farm.counterfactual_funds += SEED_FUNDS
    elif prize_id == "spare_feed":
        runstate.farm.decoupling_investment["feed"] += 1
    runstate.farm.crate_taken = True
    runstate.crates_opened += 1
    runstate.crate_opening = prize_id
    return prize["label"]


def shelf_summary():
    return f"Prestige shelf: {len(runstate.crate_shelf)} of {len(COSMETIC_ORDER)}"


def clean_shelf(raw):
    shelf = []
    if isinstance(raw, list):
        for value in raw:
            if isinstance(value, str) and value in COSMETIC_ORDER and value not in shelf:
                shelf.append(value)
    return shelf
