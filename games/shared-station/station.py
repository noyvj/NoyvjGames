"""Shared Station -- which rooms are lit, how the rings stand and which lights are nearest. Pure rules, no clock."""

import deeds


def lit_from(facts):
    return {d["id"] for d in deeds.DEEDS if deeds.done(d, facts)}


def remember(lit, facts):
    """(every lit room so far, the rooms that lit just now). Lit rooms never go dark."""
    new = lit_from(facts) - set(lit)
    return set(lit) | new, [i for i in deeds.ORDER if i in new]


def ring_counts(lit):
    return [sum(1 for i in deeds.ring_rooms(r) if i in lit) for r in range(len(deeds.RINGS))]


def rings_complete(lit):
    return sum(1 for c in ring_counts(lit) if c == deeds.RING_SIZE)


def games_lit(lit):
    return {deeds.BY_ID[i]["game"] for i in lit if i in deeds.BY_ID}


def percent(lit):
    return 100 * len(lit) // deeds.ROOMS


def nearest(lit, facts, count=None):
    """Unlit rooms, closest first: the largest share done, then the fewest steps left, then a game already started,
    then the room number."""
    def key(d):
        have, need = deeds.have(d, facts), deeds.need(d)
        return (-have / need, need - have, -min(len(facts.get(d["game"]) or ()), 1), deeds.index(d["id"]))
    rooms = sorted((d for d in deeds.DEEDS if d["id"] not in lit), key=key)
    return [d["id"] for d in rooms[:count]]
