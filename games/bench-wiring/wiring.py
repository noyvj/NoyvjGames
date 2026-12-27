"""Wiring Diagram's mechanics: screws, wires, and whether the board matches its schematic. Pure functions, no DOM.

Pins are named "TAG:0" or "TAG:1". A wire runs straight between two screws; its length is counted along the grid ducts (rows plus columns). A screw holds
two wire ends at most. Screws joined by wires, directly or through other screws, form one net."""

from itertools import permutations

SCREW_HOLDS = 2


def positions(level):
    return {"%s:%d" % (p["tag"], i): tuple(at) for p in level["parts"] for i, at in enumerate(p["pins"])}


def key(a, b):
    return (a, b) if a < b else (b, a)


def length(where, a, b):
    return abs(where[a][0] - where[b][0]) + abs(where[a][1] - where[b][1])


def total(where, wires):
    return sum(length(where, a, b) for a, b in wires)


def _side(p, q, r):
    v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (v > 0) - (v < 0)


def _within(p, q, r):
    return min(p[0], q[0]) <= r[0] <= max(p[0], q[0]) and min(p[1], q[1]) <= r[1] <= max(p[1], q[1])


def cross(p1, p2, q1, q2):
    """True when two straight wires cross or run over each other. Meeting end to end at a shared screw is fine."""
    if {p1, p2} == {q1, q2}:
        return True
    d1, d2, d3, d4 = _side(q1, q2, p1), _side(q1, q2, p2), _side(p1, p2, q1), _side(p1, p2, q2)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return True
    for d, a, b, point, others in ((d1, q1, q2, p1, (q1, q2)), (d2, q1, q2, p2, (q1, q2)), (d3, p1, p2, q1, (p1, p2)), (d4, p1, p2, q2, (p1, p2))):
        if d == 0 and point not in others and _within(a, b, point):
            return True
    return False


def degree(wires, pin):
    return sum(pin in w for w in wires)


def can_add(level, wires, a, b):
    """None if a wire from a to b may be run, otherwise the reason."""
    where = positions(level)
    if a == b:
        return "A wire needs two different screws."
    if key(a, b) in {key(x, y) for x, y in wires}:
        return "Those two screws are already joined."
    if degree(wires, a) >= SCREW_HOLDS or degree(wires, b) >= SCREW_HOLDS:
        return "A screw holds two wire ends at most."
    if level["nocross"] and any(cross(where[a], where[b], where[x], where[y]) for x, y in wires):
        return "Wires may not cross on this board."
    return None


def groups(level, wires):
    """The sets of screws joined together, ignoring lone screws."""
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            x = parent[x]
        return x

    for a, b in wires:
        parent[find(a)] = find(b)
    out = {}
    for pin in parent:
        out.setdefault(find(pin), set()).add(pin)
    return list(out.values())


def nets_done(level, wires):
    """How many of the schematic's nets are joined exactly as drawn."""
    made = groups(level, wires)
    return sum(1 for net in level["nets"] if set(net) in made)


def matches(level, wires):
    made = groups(level, wires)
    return len(made) == len(level["nets"]) and nets_done(level, wires) == len(level["nets"])


def chains(where, net):
    """Every way to join a net as one chain: (length, wires), shortest first."""
    out = []
    for order in permutations(net):
        if order[0] < order[-1]:
            wires = [key(order[i], order[i + 1]) for i in range(len(order) - 1)]
            out.append((total(where, wires), wires))
    return sorted(out)


def shortest(level, kept=()):
    """The wiring with the least wire that matches the schematic (and keeps the wires in `kept`), or None."""
    where = positions(level)
    kept = {key(a, b) for a, b in kept}
    options = []
    for net in level["nets"]:
        mine = [(size, wires) for size, wires in chains(where, net) if all(w in wires for w in kept if w[0] in net)]
        if not mine:
            return None
        options.append(mine)
    if any(not any(a in net and b in net for net in level["nets"]) for a, b in kept):
        return None
    options.sort(key=len)
    floor = [sum(o[0][0] for o in options[i:]) for i in range(len(options) + 1)]
    best = [10 ** 9, None]

    def fill(i, spent, chosen):
        if spent + floor[i] >= best[0]:
            return
        if i == len(options):
            best[0], best[1] = spent, list(chosen)
            return
        for size, wires in options[i]:
            if spent + size + floor[i + 1] >= best[0]:
                break
            if level["nocross"]:
                clash = any(cross(where[a], where[b], where[x], where[y]) for n, (a, b) in enumerate(wires) for x, y in chosen + wires[:n])
                if clash:
                    continue
            fill(i + 1, spent + size, chosen + wires)

    fill(0, 0, [])
    return best[1]
