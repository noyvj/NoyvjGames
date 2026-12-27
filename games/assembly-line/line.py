"""Assembly Line -- the floor and what happens when the line runs. Deterministic: the same pieces always do the same thing.

A floor is {"w", "h", "feeders": [(cell, dir, raw)], "dock": cell or None, "pillars": set}. A layout is {anchor cell: (tool id, dir)}.
Directions: 0 up, 1 right, 2 down, 3 left. Squares are numbered y * w + x."""

import parts

STEP = ((0, -1), (1, 0), (0, 1), (-1, 0))
DIR_WORDS = ("up", "right", "down", "left")


def square_name(cell, w):
    return "ABCDEFGHIJ"[cell % w] + str(cell // w + 1)


def move(floor, cell, d, steps=1):
    """The square `steps` squares away, or None when that is off the floor."""
    w, h = floor["w"], floor["h"]
    x, y = cell % w + STEP[d][0] * steps, cell // w + STEP[d][1] * steps
    return y * w + x if 0 <= x < w and 0 <= y < h else None


def fixed_cells(floor):
    """Squares nothing can be put on."""
    out = set(floor["pillars"])
    out.update(f[0] for f in floor["feeders"])
    if floor["dock"] is not None:
        out.add(floor["dock"])
    return out


def covered(floor, anchor, tool, d):
    """The squares a piece would cover, or None when part of it would be off the floor."""
    cells = []
    for k in range(parts.TOOLS[tool]["span"]):
        c = move(floor, anchor, d, k)
        if c is None:
            return None
        cells.append(c)
    return cells


def occupancy(floor, layout):
    """{covered square: anchor square}."""
    out = {}
    for anchor, (tool, d) in layout.items():
        for c in covered(floor, anchor, tool, d) or ():
            out[c] = anchor
    return out


def fits(floor, layout, anchor, tool, d):
    """Why a piece cannot go there ("" when it can). A piece already anchored there is replaced."""
    cells = covered(floor, anchor, tool, d)
    if cells is None:
        return "It would hang off the floor."
    if set(cells) & fixed_cells(floor):
        return "Something is already fixed there."
    others = {k: v for k, v in layout.items() if k != anchor}
    if set(cells) & set(occupancy(floor, others)):
        return "Another piece is in the way."
    return ""


def figures(layout):
    """(parts, space, cost)."""
    tools = [parts.TOOLS[t] for t, _d in layout.values()]
    return (len(tools), sum(t["span"] for t in tools), sum(t["cost"] for t in tools))


class _Stop(Exception):
    def __init__(self, cell, why):
        super().__init__(why)
        self.cell, self.why = cell, why


def run(floor, layout, target=None, free=False):
    """Send every feeder's part along the line. Returns
    {"ok", "cell", "why", "delivered": [items], "paths": [[(cell, item), ...]], "made": [items], "unused": [anchors]}.

    With a `target`, ok means exactly that item reaches the dock and nothing is left over. On the free floor each feeder is tried on its own
    terms: a feeder with no piece beside it is left alone and ok means at least one item reached the dock."""
    occ = occupancy(floor, layout)
    used, waiting, joined = set(), {}, set()
    delivered, paths, made, problems = [], [], [], []
    streams = []
    for cell, d, raw in floor["feeders"]:
        first = move(floor, cell, d)
        if free and (first is None or first not in occ and first != floor["dock"]):
            continue
        streams.append((cell, d, raw))

    def walk(origin, d, item):
        path = [(origin, item)]
        paths.append(path)
        cell = move(floor, origin, d)
        last = origin
        while True:
            what = parts.item_name(item)
            if cell is None:
                raise _Stop(last, "The %s rides off the edge of the floor." % what)
            path.append((cell, item))
            if cell == floor["dock"]:
                delivered.append(item)
                return
            anchor = occ.get(cell)
            if anchor is None:
                why = "a pillar" if cell in floor["pillars"] else "a feeder" if cell in fixed_cells(floor) else "nothing there"
                raise _Stop(cell, "The %s stops at %s: there is %s." % (what, square_name(cell, floor["w"]), why))
            tool, out = layout[anchor]
            where = square_name(anchor, floor["w"])
            if (d + 2) % 4 == out:
                raise _Stop(anchor, "The %s meets the front of the piece at %s, which faces the other way." % (what, where))
            if tool == "joiner":
                if anchor in joined:
                    raise _Stop(anchor, "The joiner at %s has already made its toy." % where)
                if anchor not in waiting:
                    waiting[anchor] = item
                    return
                other = waiting.pop(anchor)
                result = parts.join(other, item)
                if result is None:
                    raise _Stop(anchor, "The joiner at %s cannot fit a %s to a %s." % (where, parts.item_name(other), what))
                joined.add(anchor)
                item = result
                made.append(item)
                path.append((anchor, item))
            else:
                if anchor != cell:
                    raise _Stop(cell, "The %s runs into the middle of the long piece that starts at %s." % (what, where))
                if anchor in used:
                    raise _Stop(anchor, "The piece at %s already carries another part." % where)
                used.add(anchor)
                for op in parts.TOOLS[tool]["ops"]:
                    result = parts.apply_op(op, item)
                    if result is None:
                        raise _Stop(anchor, "The %s at %s cannot work a %s." % (parts.OP_NAMES[op], where, parts.item_name(item)))
                    item = result
                    made.append(item)
                    path.append((anchor, item))
            d = out
            last = cell
            cell = move(floor, anchor, d, parts.TOOLS[tool]["reach"])

    for cell, d, raw in streams:
        try:
            walk(cell, d, raw)
        except _Stop as stop:
            problems.append(stop)
            if not free:
                break
    if not problems and waiting:
        anchor = sorted(waiting)[0]
        problems.append(_Stop(anchor, "The joiner at %s holds a %s and is still waiting for its second part." %
                              (square_name(anchor, floor["w"]), parts.item_name(waiting[anchor]))))
    if not problems and not free:
        if not delivered:
            problems.append(_Stop(floor["dock"], "Nothing reached the loading dock."))
        elif len(delivered) > 1:
            problems.append(_Stop(floor["dock"], "Two parcels reached the dock. This order wants just one toy."))
        elif delivered[0] != target:
            problems.append(_Stop(floor["dock"], "A %s reached the dock, but the order is for a %s." %
                                  (parts.item_name(delivered[0]), parts.item_name(target))))
    if free and not problems and not delivered:
        problems.append(_Stop(None, "Nothing reached the dock. Put a piece beside a feeder and lead it there."))
    stop = problems[0] if problems else None
    ok = bool(delivered) if free else stop is None
    return {"ok": ok, "cell": stop.cell if stop else None, "why": stop.why if stop else "", "delivered": delivered,
            "paths": paths, "made": made, "unused": sorted(a for a in layout if a not in used and a not in joined and a not in waiting)}


# ---- designs as text (three characters a piece), for saves and the Design Book ------------------------------------------------
_CELLS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def encode(layout):
    return "".join(_CELLS[a] + parts.TOOLS[t]["code"] + str(d) for a, (t, d) in sorted(layout.items()))


def decode(floor, code, tools=None):
    """The layout a text stands for, or None when any of it does not fit this floor (or uses a tool not in `tools`)."""
    if not isinstance(code, str) or len(code) % 3 or len(code) > 3 * floor["w"] * floor["h"]:
        return None
    layout = {}
    for i in range(0, len(code), 3):
        cell, tool, d = _CELLS.find(code[i]), parts.BY_CODE.get(code[i + 1]), "0123".find(code[i + 2])
        if not 0 <= cell < floor["w"] * floor["h"] or tool is None or d < 0 or cell in layout or (tools is not None and tool not in tools):
            return None
        if fits(floor, layout, cell, tool, d):
            return None
        layout[cell] = (tool, d)
    return layout
