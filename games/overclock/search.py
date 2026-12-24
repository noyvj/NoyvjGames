"""Overclock -- a beam search over the ring rules. It proves every medal is reachable (tools/solve.py) and answers "Suggest a move"."""

from engine import CHARGE, ID, OFF


def state_key(fight):
    return (tuple((s[ID], s[CHARGE], s[OFF]) for s in fight.ring), fight.hull, fight.shield, fight.heat, fight.peak_heat > 6,
            fight.enemy_hp, fight.enemy_shield, fight.script_i, fight.mark, fight.decoy, tuple(fight.last))


def moves(fight):
    """Every distinct (swaps, fight after swapping) for one turn, fewest swaps first."""
    seen = {tuple((s[ID], s[CHARGE], s[OFF]) for s in fight.ring)}
    out = [((), fight)]
    frontier = [((), fight)]
    for _ in range(fight.swaps_max - fight.swaps_used):
        following = []
        for path, state in frontier:
            for i in range(len(state.ring)):
                child = state.clone()
                child.swap(i)
                key = tuple((s[ID], s[CHARGE], s[OFF]) for s in child.ring)
                if key not in seen:
                    seen.add(key)
                    following.append((path + (i,), child))
        out += following
        frontier = following
    return out


def turns(fight):
    """Every (swaps, overclock, fight after the turn)."""
    for path, ready in moves(fight):
        for overclock in (False, True):
            if overclock and ready.ring[0][OFF]:
                continue
            child = ready.clone()
            child.fire(overclock)
            yield path, overclock, child


def worth(fight):
    """Lower is better: mostly the enemy's remaining health, then our own condition."""
    charge = sum(s[CHARGE] for s in fight.ring)
    offline = sum(1 for s in fight.ring if s[OFF])
    return (fight.enemy_hp + fight.enemy_shield * 0.8 - fight.hull * 0.7 - fight.shield * 0.2 + fight.heat * 0.6 - fight.mark * 2
            - charge * 0.5 - fight.decoy * 4 + offline * 2)


def solve(starts, width=400, limit=30, accept=None):
    """The quickest win found from any of `starts` (a list of fights). Returns (winning fight, start index, [(swaps, oc)]) or None.

    Among wins on the same turn the one with the most hull is returned. `accept(fight)` filters out states that are not allowed."""
    beam = [(f, i, ()) for i, f in enumerate(starts)]
    for _turn in range(limit):
        following, seen, wins = [], set(), []
        for fight, origin, path in beam:
            for swaps, overclock, child in turns(fight):
                if child.outcome == "lost" or (accept and not accept(child)):
                    continue
                history = path + ((swaps, overclock),)
                if child.outcome == "won":
                    wins.append((child, origin, history))
                    continue
                key = state_key(child)
                if key not in seen:
                    seen.add(key)
                    following.append((child, origin, history))
        if wins:
            best = max(wins, key=lambda w: w[0].hull)
            return best[0], best[1], list(best[2])
        if not following:
            return None
        following.sort(key=lambda item: worth(item[0]))
        beam = following[:width]
    return None


def suggest(fight, depth=3, width=60):
    """A good next turn: (swaps, overclock), looking `depth` turns ahead. None when every move loses."""
    beam = [(fight, None)]
    best = None
    for _ in range(depth):
        following, seen = [], set()
        for state, first in beam:
            for swaps, overclock, child in turns(state):
                if child.outcome == "lost":
                    continue
                opening = first if first is not None else (swaps, overclock)
                if child.outcome == "won":
                    return opening
                key = state_key(child)
                if key not in seen:
                    seen.add(key)
                    following.append((child, opening))
        if not following:
            break
        following.sort(key=lambda item: worth(item[0]))
        beam = following[:width]
        best = beam[0][1]
    return best
