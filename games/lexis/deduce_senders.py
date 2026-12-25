"""Lexis -- the checker for the Evidence board's cases (same guarantee as the other checkers).

For every reading of a planet's language that its transmissions allow, each fragment is read and every
sender's habit tried against it. A case is identifiable when all those readings leave exactly the same one
sender. Planet 3 takes the things (planet 2) and numbers (planet 1) as known, as deduce_bridge does.
"""

import deduce_bridge
import deduce_compound
from bridge import Stock
from compound import all_valid_glyphs, read_glyph
from senders import CASES


def _probe_stock():
    """One of everything, so both a bringing (up to six more) and a clearing away show."""
    return Stock(tuple((read_glyph(g).label(), 1) for g in all_valid_glyphs()))


def said(case, reading, fragment):
    """What `reading` makes of one fragment, in the shape the case's habits test (None when it makes nothing)."""
    if case == "compound":
        items = [deduce_compound.read(reading, glyph) for glyph in fragment.split()]
        return None if None in items else [(i.root, i.size) for i in items]
    noun = read_glyph(fragment.split()[0])
    before = _probe_stock()
    after, reply = deduce_bridge.evaluate(reading, fragment, before)
    amount = after.count(noun.label()) - before.count(noun.label())
    deed = "asks" if reply else "brings" if amount > 0 else "removes" if amount < 0 else None
    return None if deed is None else (deed, noun.root, noun.size, amount)


def fitting(case, reading, fragments):
    """The ids of the senders whose habit holds for every one of `fragments` under this reading."""
    read = [said(case, reading, f) for f in fragments]
    return tuple(s["id"] for s in CASES[case]["senders"] if all(r is not None and s["fits"](r) for r in read))


def readings(case, scenes):
    module = deduce_compound if case == "compound" else deduce_bridge
    return module.consistent_readings(scenes)


def identifiable(case, scenes, fragments=None):
    """The one sender the scenes and fragments settle on, or None when they do not."""
    fragments = CASES[case]["fragments"] if fragments is None else fragments
    found = {fitting(case, r, fragments) for r in readings(case, scenes)}
    if len(found) != 1:
        return None
    fits = found.pop()
    return fits[0] if len(fits) == 1 else None
