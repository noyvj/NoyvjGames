"""Circuit Playground -- reading the shape of a board: what is in series, what is in parallel, what is lit. Used by the job checks and
the Discoveries. Closed switches, buttons and ammeters count as plain joins here, so "in series" means what a person would mean."""

import board as boards
import parts
import readings
import solver

LOADS = ("resistor", "lamp", "led", "buzzer", "diode")
CHAIN = LOADS + ("battery", "capacitor")
GLOWERS = ("lamp", "led", "buzzer")


def merged(board):
    """terminal -> net, with closed contacts and ammeters counted as joins."""
    joined = board.copy()
    for p in joined.sorted_parts():
        if p.kind == "ammeter" or (p.kind in parts.SWITCHES and p.closed):
            joined.wires.append(boards.key("%da" % p.slot, "%db" % p.slot))
    return solver.nets(joined)[0]


def ends(board, of, part):
    return of["%da" % part.slot], of["%db" % part.slot]


def flows(sol, part, amps=readings.DARK_AMPS):
    return abs(float(sol.current.get(part.slot, 0))) >= amps


def series_groups(board):
    """Lists of parts that share one path: they meet at points where nothing else is joined."""
    of = merged(board)
    chain = board.of(*CHAIN)
    at = {}
    for p in chain:
        for net in ends(board, of, p):
            at.setdefault(net, []).append(p.slot)
    # a pot end also occupies a point
    for p in board.of("pot"):
        for t in p.terminals():
            at.setdefault(of["%d%s" % (p.slot, t)], []).append(-1 - p.slot)
    roots = {p.slot: p.slot for p in chain}
    for net, slots in at.items():
        if len(slots) == 2 and slots[0] != slots[1] and min(slots) >= 0:
            solver._union(roots, slots[0], slots[1])
    groups = {}
    for p in chain:
        groups.setdefault(solver._find(roots, p.slot), []).append(p)
    return [g for g in groups.values() if len(g) > 1]


def in_series(board, sol, kinds):
    """A current-carrying path holding at least these kinds, one part for each entry."""
    for group in series_groups(board):
        have = [p.kind for p in group if flows(sol, p)]
        if all(have.count(k) >= kinds.count(k) for k in kinds):
            return True
    return False


def parallel_pairs(board, sol):
    """Pairs of loads joined across the same two points, both carrying a current."""
    of = merged(board)
    live = [p for p in board.of(*LOADS) if flows(sol, p)]
    out = []
    for i, a in enumerate(live):
        for b in live[i + 1:]:
            ea, eb = set(ends(board, of, a)), set(ends(board, of, b))
            if len(ea) == 2 and ea == eb:
                out.append((a, b))
    return out


def parallel_group(board, sol, kind):
    """The most parts of one kind joined across the same two points, all carrying a current."""
    of = merged(board)
    count = {}
    for p in board.of(kind):
        e = frozenset(ends(board, of, p))
        if len(e) == 2 and flows(sol, p):
            count[e] = count.get(e, 0) + 1
    return max(count.values(), default=0)


def lit(sol, part):
    return 1 <= readings.level(part, sol) <= 4


def lit_count(board, sol, kind):
    return sum(1 for p in board.of(kind) if lit(sol, p))


def switches(board):
    return board.of(*parts.SWITCHES)


def rows(board):
    """(row number, board copy) for every on/off combination of the switches; the first switch is the highest bit."""
    found = switches(board)
    for r in range(1 << len(found)):
        copy = board.copy()
        for i, p in enumerate(found):
            copy.parts[p.slot].closed = bool(r >> (len(found) - 1 - i) & 1)
        yield r, copy


def truth(board, kind):
    """ "0001" and so on: is some part of this kind lit, for every switch setting. None with more than 4 switches."""
    if not switches(board) or len(switches(board)) > 4 or not board.of(kind):
        return None
    out = []
    for _r, copy in rows(board):
        sol = solver.solve(copy)
        out.append("1" if lit_count(copy, sol, kind) else "0")
    return "".join(out)


def balanced_bridge(board, sol):
    """Two resistor pairs across a battery, a voltmeter between the two middles, and nothing on it."""
    of = sol.net
    resistors = board.of("resistor")
    for battery in board.of("battery"):
        plus, minus = of["%da" % battery.slot], of["%db" % battery.slot]
        middles = set()
        for top in resistors:
            for bottom in resistors:
                if top is bottom:
                    continue
                t, b = set(ends(board, of, top)), set(ends(board, of, bottom))
                if plus in t and minus in b and len(t & b) == 1:
                    mid = (t & b).pop()
                    if mid not in (plus, minus) and flows(sol, top, 0.0001):
                        middles.add((mid, top.slot, bottom.slot))
        for meter in board.of("voltmeter"):
            m = set(ends(board, of, meter))
            found = [x for x in middles if x[0] in m]
            for x in found:
                for y in found:
                    if x[0] != y[0] and {x[1], x[2]}.isdisjoint({y[1], y[2]}) and abs(float(sol.drop[meter.slot])) < 0.02:
                        return True
    return False


def dimmer(board, sol):
    """A lamp or LED glowing below full, that the potentiometer's dial really changes."""
    pots = board.of("pot")
    for glow in board.of("lamp", "led"):
        if not 1 <= readings.level(glow, sol) <= 3:
            continue
        for pot in pots:
            seen = []
            for pos in (0, 10):
                copy = board.copy()
                copy.parts[pot.slot].pos = pos
                seen.append(abs(float(solver.solve(copy).current[glow.slot])))
            if abs(seen[0] - seen[1]) > 0.001:
                return True
    return False


def both_supply(board, sol):
    """Two batteries across the same two points, each giving current."""
    of = merged(board)
    live = [p for p in board.of("battery") if float(sol.current[p.slot]) >= 0.005]
    return any(ends(board, of, x) == ends(board, of, y) for i, x in enumerate(live) for y in live[i + 1:])
