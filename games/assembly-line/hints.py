"""Assembly Line -- suggestions, only when asked. Each one works from the floor as it is towards a stored design that is known to work:
where to look, then what to do, then the move made for you. They aim at the first medal the order does not have yet."""

import floors
import line
import parts


def aim(state):
    """The metric a suggestion works towards: the cheapest design first, then each missing medal. None when all three are held."""
    held = state.medals.get(state.current)
    if held is None:
        return "cost"
    return next((m for m in floors.METRICS if m not in held), None)


def reference(fid, metric):
    return floors.decode(fid, floors.get(fid)["refs"][floors.METRICS.index(metric)])


def in_walk_order(fid, layout):
    """The pieces of a working design, in the order the parts meet them."""
    floor = floors.floor(fid)
    occ = line.occupancy(floor, layout)
    order = []
    for path in floors.run(fid, layout)["paths"]:
        for cell, _item in path:
            anchor = occ.get(cell)
            if anchor is not None and anchor not in order:
                order.append(anchor)
    return order + sorted(a for a in layout if a not in order)


def suggestion(state):
    """{"look", "say", "move", "cells"} or None."""
    fid = state.current
    if fid is None or fid == floors.FREE_ID:
        return None
    metric = aim(state)
    if metric is None:
        return None
    want = reference(fid, metric)
    have = state.layout
    name = floors.MEDALS[metric]
    width = floors.get(fid)["w"]
    for anchor in in_walk_order(fid, want):
        if have.get(anchor) == want[anchor]:
            continue
        tool, d = want[anchor]
        where = line.square_name(anchor, width)
        return {"look": "For a %s design, look at square %s." % (name, where),
                "say": "Put a %s on %s, facing %s." % (parts.TOOLS[tool]["name"].lower(), where, line.DIR_WORDS[d]),
                "move": {"anchor": anchor, "tool": tool, "dir": d}, "cells": [anchor]}
    extra = sorted(a for a in have if a not in want)
    if extra:
        where = line.square_name(extra[0], width)
        return {"look": "For a %s design, look at square %s." % (name, where), "say": "The piece at %s is not needed: take it away." % where,
                "move": {"anchor": extra[0], "tool": None, "dir": 0}, "cells": [extra[0]]}
    return {"look": "Your floor already makes a %s design." % name, "say": "Run the line to ship it.", "move": None, "cells": []}


def place_over(fid, layout, anchor, tool, d):
    """`layout` with the piece put down, anything in its way taken up first."""
    out = dict(layout)
    out.pop(anchor, None)
    if tool is None:
        return out
    floor = floors.floor(fid)
    wanted = set(line.covered(floor, anchor, tool, d))
    for other in list(out):
        t, od = out[other]
        if wanted & set(line.covered(floor, other, t, od)):
            del out[other]
    out[anchor] = (tool, d)
    return out
