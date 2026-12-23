"""Zero-G Shift -- progress is a function of the cleared bays; nothing here counts time.

`cleared` is a dict bay id -> the fewest moves the bay has been cleared in. A medal is read from that number and the bay's par:
Par (at par), Close (within 3 moves of par) or Done (any clear). Every deck and every bay is open from the start, so nothing is
locked and nothing here decides what can be played."""

import bays

NEAR = 3
MEDALS = ("par", "close", "done")
MEDAL_WORDS = {"par": "Par", "close": "Par + 3", "done": "Done"}


def medal(bay, best):
    """The medal for clearing `bay` in `best` moves, or None when the bay is not cleared."""
    if best is None:
        return None
    if best <= bay.par:
        return "par"
    return "close" if best <= bay.par + NEAR else "done"


def par_medals(cleared):
    return sum(1 for bid, n in cleared.items() if bid in bays.BY_ID and n <= bays.BY_ID[bid].par)


def deck_cleared(cleared, deck):
    return sum(1 for bid in bays.DECK_LIST[deck]["bays"] if bid in cleared)


def deck_par(cleared, deck):
    return sum(1 for bid in bays.DECK_LIST[deck]["bays"] if bid in cleared and cleared[bid] <= bays.BY_ID[bid].par)


def decks_done(cleared):
    return sum(1 for d, deck in enumerate(bays.DECK_LIST) if deck_cleared(cleared, d) == len(deck["bays"]))


def decks_par_perfect(cleared):
    return sum(1 for d, deck in enumerate(bays.DECK_LIST) if deck_par(cleared, d) == len(deck["bays"]))


def totals(cleared):
    return {"bays": len(bays.ALL_BAYS), "cleared": len(cleared), "par": par_medals(cleared), "decks": len(bays.DECK_LIST),
            "decks_done": decks_done(cleared)}


def next_bay(cleared, bay_id):
    """The next bay after `bay_id` (going round once) that is not cleared yet; None when every bay is cleared."""
    order = bays.ORDER
    if bay_id not in order:
        return None
    start = order.index(bay_id)
    for other in order[start + 1:] + order[:start]:
        if other not in cleared:
            return other
    return None
