"""Orbital Postmaster -- an exhaustive search for the fewest-fuel plan of a round, using the very rules in sim.py. It proves every round can be
finished and gives its Thrifty figure. Dijkstra on fuel burned, then hops."""

import heapq
from itertools import permutations

import sim

LIMIT = 200000


def load_choices(rnd, tug):
    """Every ordered choice of the parcels waiting here (the empty choice first)."""
    waiting = tug.waiting_at(rnd, tug.here)
    room = rnd["cap"]
    out = [()]
    for size in range(1, min(len(waiting), room) + 1):
        out.extend(permutations(waiting, size))
    return out


def _key(tug):
    return (tug.here, tug.fuel, tug.hold, tug.done, tug.fed, tuple(sorted(tug.warm.items())), tug.hop % 2)


def _starts(rnd, plain, rack):
    base = sim.Tug(rnd)
    for loads in load_choices(rnd, base):
        tug = base.copy()
        sim.dock(rnd, tug, loads, plain, rack)
        yield tug, ((rnd["home"], loads),)


def solve(rnd, plain=False, rack=False, limit=LIMIT, max_hops=sim.MAX_HOPS):
    """The best plan as {"fuel", "hops", "stops"}, or None when there is none (or the search grows past `limit` states)."""
    heap, seen, count = [], {}, 0
    for tug, stops in _starts(rnd, plain, rack):
        heapq.heappush(heap, (0, 0, count, tug, stops))
        count += 1
    while heap:
        spent, hops, _n, tug, stops = heapq.heappop(heap)
        if tug.all_done(rnd):
            return {"fuel": spent, "hops": hops, "stops": [[s, list(l)] for s, l in stops]}
        key = _key(tug)
        if key in seen and seen[key] <= hops:
            continue
        seen[key] = hops
        if len(seen) > limit:
            return None
        if hops >= max_hops:
            continue
        for to, _cost in sim.neighbours(rnd, tug.here):
            flown = tug.copy()
            _events, fail = sim.fly(rnd, flown, to, plain)
            if fail:
                continue
            for loads in load_choices(rnd, flown):
                after = flown.copy()
                sim.dock(rnd, after, loads, plain, rack)
                # a load that did nothing (hoarder, shut hatch) repeats the empty choice
                if loads and after.hold == _docked_empty(rnd, flown, plain, rack).hold:
                    continue
                heapq.heappush(heap, (after.spent, hops + 1, count, after, stops + ((to, loads),)))
                count += 1
    return None


def _docked_empty(rnd, tug, plain, rack):
    other = tug.copy()
    sim.dock(rnd, other, (), plain, rack)
    return other
