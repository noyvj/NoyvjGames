"""Fogwalk -- the walker: how to carry lanterns to a landmark or to unmapped ground, one move at a time.

With four lanterns at most two stand on a final square, so two or more are always free to walk a chain: set the next one on the furthest lit square
of the way there, which lights the square beyond it. The suggestions use this, and the tests use it to prove every valley can be completed."""

import maker
import terrain

_finals = {}


def finals(valley, mark):
    key = (valley["ground"], mark["rule"], tuple(mark["cells"]))
    if key not in _finals:
        _finals[key] = maker.finals(valley, mark)
    return _finals[key]


def walk(valley, lamps, goals, kept=()):
    """The next move towards a lantern standing on every square of `goals`: ("set", cell), ("lift", cell) or None when they all stand.
    A lantern in `kept` is never picked up."""
    for goal in goals:
        if goal in lamps:
            continue
        way = terrain.path(valley, goal)
        light = terrain.lit(valley, lamps)
        target = goal if light >> goal & 1 else next(c for c in reversed(way[1:]) if light >> c & 1)
        if len(lamps) < valley["lanterns"]:
            return ("set", target)
        for lamp in lamps:                       # oldest first
            if lamp not in goals and lamp not in kept and terrain.lit(valley, [c for c in lamps if c != lamp]) >> target & 1:
                return ("lift", lamp)
        return None
    return None


def toward(valley, lamps, mark, kept=()):
    """The next move towards showing one landmark."""
    goals = finals(valley, mark)
    move = walk(valley, lamps, goals, kept)
    if move:
        return move
    if kept and any(c not in lamps for c in goals):
        return None                             # the kept lanterns are in the way: lifting a spare one would only be set down again
    spare = [c for c in lamps if c not in goals and c not in kept]
    return ("lift", spare[0]) if spare else None


def explore(valley, lamps, mapped, kept=()):
    """The next move towards ground that has never been lit, or None when the whole valley is mapped."""
    missing = terrain.mappable(valley) & ~(mapped | terrain.lit(valley, lamps))
    if not missing:
        return None
    spots = [c for c in terrain.bits(terrain.reach(valley)) if terrain.block(c, valley["n"]) & missing]
    goal = min(spots, key=lambda c: (len(terrain.path(valley, c)), c))
    return walk(valley, lamps, (goal,), kept)


def nearest(valley, found):
    """The unfound landmark with the shortest way from the gate, or None."""
    left = [m for m in valley["marks"] if m["id"] not in found]
    if not left:
        return None
    return min(left, key=lambda m: (max((len(terrain.path(valley, c)) for c in finals(valley, m)), default=0), m["id"]))


def apply(valley, lamps, move):
    kind, cell = move
    return lamps + [cell] if kind == "set" else [c for c in lamps if c != cell]


def solve(valley, lamps=(), found=(), mapped=0, limit=2000):
    """Catalogue every landmark and map every square. Returns (moves, found ids, mapped mask, lantern sets)."""
    lamps, found, moves = list(lamps), set(found), []

    def look():
        light = terrain.lit(valley, lamps)
        found.update(m["id"] for m in valley["marks"] if terrain.seen_by_rule(valley, lamps, m, light))
        return light

    mapped |= look()
    target = None
    for _ in range(limit):
        if target is None or target["id"] in found:
            target = nearest(valley, found)
        move = toward(valley, lamps, target) if target else explore(valley, lamps, mapped)
        if move is None:
            break
        lamps = apply(valley, lamps, move)
        moves.append(move)
        mapped |= look()
    return moves, found, mapped, lamps


def sets_needed(valley):
    """How many lantern set-downs the walker takes to catalogue every landmark from an empty valley (the Light step mark is built from this)."""
    lamps, found, n = [], set(), 0
    target = None
    while True:
        light = terrain.lit(valley, lamps)
        found.update(m["id"] for m in valley["marks"] if terrain.seen_by_rule(valley, lamps, m, light))
        if target is None or target["id"] in found:
            target = nearest(valley, found)
        if target is None:
            return n
        move = toward(valley, lamps, target)
        lamps = apply(valley, lamps, move)
        n += move[0] == "set"
