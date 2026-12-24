"""Binary Bakery -- the exhaustive solver. For each row it tries every one of the 2**n settings (no row is wider than 12 trays), keeps the ones that honour
stuck and already-baked switches and could still be part of a right answer, then combines the rows and keeps only what orders.filled() accepts. So every
"this slip can be filled" and "there is exactly one way" is proved by trying everything, never argued."""

from itertools import product

import bits
import orders

MAX_TRAYS = 12


def row_settings(row):
    """Every setting a player can actually reach on one row."""
    n = len(row["trays"])
    assert n <= MAX_TRAYS
    if row["fixed"] is not None:
        return [tuple(row["fixed"])]
    return [s for s in bits.all_settings(n) if all(s[i] == state for i, state in row["stuck"].items())]


def _useful(order, index, row, setting):
    made = bits.value(row["trays"], setting)
    if order["kind"] == "batch":
        return made in order["bags"]
    if order["kind"] == "add":
        if row["fixed"] is not None:
            return True
        already = sum(bits.value(r["trays"], r["fixed"]) for r in order["rows"] if r["fixed"] is not None)
        return made == order["total"] - already
    return made == row["target"]


_CACHE = {}


def solutions(order):
    """Every full answer to the slip, as tuples of row settings."""
    key = None if order.get("practice") else order.get("id")      # practice slips share one id, so they are never remembered
    found = _CACHE.get(key) if key else None
    if found is None:
        choices = [[s for s in row_settings(row) if _useful(order, i, row, s)] for i, row in enumerate(order["rows"])]
        found = [combo for combo in product(*choices) if orders.filled(order, combo)]
        if key:
            _CACHE[key] = found
    return found


def flips(order, settings, answer):
    return sum(bits.distance(a, b) for a, b in zip(settings, answer))


def nearest(order, settings):
    """The right answer that needs the fewest more flips from here (ties: the first in counting order)."""
    return min(solutions(order), key=lambda answer: (flips(order, settings, answer), answer))


def fewest(order):
    """The fewest flips that fill the slip from its starting switches."""
    start = orders.start(order)
    return flips(order, start, nearest(order, start))
