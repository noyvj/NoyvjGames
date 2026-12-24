"""Loadout Lab -- the hint ladder (nudge, one part, a whole passing build) and the separate clue about the Broken build. Free, only on request."""

import calc
import parts
from parts import SLOTS, STAT_NAMES, STATS

LOW_TIPS = {"heat": "Finned Shell, Fan Vane and Frost Cell take Heat away.", "mass": "The light parts are on every shelf: Solar Leaf, Spring Legs, "
            "Reed Frame and Fan Vane."}


def answer(data):
    """The one build the ladder shows: the lightest passing build (the lowest code among equals). The same every time."""
    rows = calc.table(data["rig"])
    return min(calc.passing(data["rig"], data["req"]), key=lambda c: (rows[c]["mass"], c))


def nudge(data):
    """Name the hardest single requirement and why."""
    rows = calc.table(data["rig"])
    counts = [(sum(1 for s in rows.values() if calc.meets(s, (req,))), STATS.index(req[0]), req) for req in data["req"]]
    n, _order, (stat, op, number) = min(counts)
    out = "Start with %s: only %s of the %s builds meet it on this bench." % (calc.req_words(stat, op, number), format(n, ","), format(len(rows), ","))
    if op == "max" and stat in LOW_TIPS:
        return out + " " + LOW_TIPS[stat]
    if op == "max":
        return out + " Look for the parts that add the least %s." % STAT_NAMES[stat]
    top = max((p for slot in SLOTS for p in parts.PARTS[slot]), key=lambda p: p["stats"][stat])
    extra = " The biggest plain %s number on the shelf is the %s." % (STAT_NAMES[stat], top["name"])
    return out + (extra if op == "min" else " An exact number: get close first, then swap one part at a time.")


def hint_part(data, bench):
    """(slot number, part number) from the answer build: the first one the bench does not already have."""
    code = answer(data)
    for n, ch in enumerate(code):
        if bench[n] != ch:
            return n, int(ch)
    return 0, int(code[0])


def broken_clue(data):
    """A one-line pointer to what makes the Broken build so strong, without naming all four parts."""
    _top, leaders = calc.best(data["rig"], data["head"])
    code = leaders[0]
    pairs = [pair["name"] for pair, _names in calc.pairs_in(code)]
    tool = parts.parts_of(code)[3]
    head = STAT_NAMES[data["head"]]
    pieces = []
    if pairs:
        pieces.append("the %s" % " and the ".join(pairs))
    if tool["convert"]:
        pieces.append("the %s (it %s)" % (tool["name"], tool["note"][0].lower() + tool["note"][1:].rstrip(".")))
    if not pieces:
        pieces.append("the %s and the %s" % (parts.parts_of(code)[0]["name"], parts.parts_of(code)[1]["name"]))
    return ("Somewhere on this bench is a build with far more %s than the brief asks for. Look at what happens with %s. It need not pass the brief."
            % (head, " together with ".join(pieces)))
