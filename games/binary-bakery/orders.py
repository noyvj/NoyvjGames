"""Binary Bakery -- the order spike: every slip, in chapter order, with its id and number. Nothing here is generated or random: each slip is written by hand
in the orders_*.py modules and checked by the solver (solver.py) in the tests. Every chapter and every slip is open from the start."""

import bits
import orders_1
import orders_2
import orders_3
import orders_4
import orders_5
import orders_6
import slips

MODULES = (orders_1, orders_2, orders_3, orders_4, orders_5, orders_6)
LETTERS = "abcdefgh"

CHAPTERS = []
ALL = []
for _c, _module in enumerate(MODULES):
    _ids = []
    for _i, _slip in enumerate(_module.SLIPS):
        _order = dict(_slip, id="%s%d" % (LETTERS[_c], _i + 1), chapter=_c, number=len(ALL) + 1)
        ALL.append(_order)
        _ids.append(_order["id"])
    CHAPTERS.append({"number": _c + 1, "title": _module.TITLE, "blurb": _module.BLURB, "ids": tuple(_ids)})

BY_ID = {o["id"]: o for o in ALL}
TOTAL = len(ALL)


def start(order):
    """The rows as they are when the slip is picked up: every switch off, except stuck and already-baked ones."""
    out = []
    for row in order["rows"]:
        if row["fixed"] is not None:
            out.append(tuple(row["fixed"]))
        else:
            out.append(tuple(row["stuck"].get(i, 0) for i in range(len(row["trays"]))))
    return out


def movable(row, i):
    """True when the player may flip this switch."""
    return row["fixed"] is None and i not in row["stuck"]


def counts(order, settings):
    return [bits.value(row["trays"], setting) for row, setting in zip(order["rows"], settings)]


def filled(order, settings):
    """The only rule: is this order right with these switches?"""
    made = counts(order, settings)
    for row, setting in zip(order["rows"], settings):
        if len(setting) != len(row["trays"]):
            return False
        if row["fixed"] is not None and tuple(setting) != tuple(row["fixed"]):
            return False
        if any(setting[i] != state for i, state in row["stuck"].items()):
            return False
    if order["kind"] == "batch":
        return sorted(made) == sorted(order["bags"])
    if order["kind"] == "add":
        return sum(made) == order["total"]
    return all(count == row["target"] for count, row in zip(made, order["rows"]))


assert set(o["kind"] for o in ALL) <= set(slips.KINDS)
