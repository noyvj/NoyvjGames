"""Assay Bench's balance and solver. Pure Python, no DOM, no clock, no luck.

One sample is odd: heavier (+1) or lighter (-1) than the rest. A "case" is (sample, direction). The balance is not a lottery: after each weighing it
gives whichever result leaves the hardest set of cases (worked out, never random), so no weighing can get lucky and a bench is only won by weighings
that would work whatever the truth is. `depth` is the fewest weighings that always finish, proved by trying every split.

A state is (either, heavy, light): how many samples could be odd in either direction, only heavy, or only light. All other samples are known good."""

from functools import lru_cache


@lru_cache(maxsize=None)
def splits(u, h, l, good):
    """Every weighing by kind, as (left, right) counts of (either, heavy, light, good)."""
    out = []
    for au in range(u + 1):
        for bu in range(u - au + 1):
            for ah in range(h + 1):
                for bh in range(h - ah + 1):
                    for al in range(l + 1):
                        for bl in range(l - al + 1):
                            gap = (au + ah + al) - (bu + bh + bl)
                            ag, bg = max(-gap, 0), max(gap, 0)
                            if ag + bg <= good and au + ah + al + ag:
                                out.append(((au, ah, al, ag), (bu, bh, bl, bg)))
    return out


def outcomes(state, left, right):
    """The state after each result that could happen."""
    u, h, l = state
    (au, ah, al, _), (bu, bh, bl, _) = left, right
    out = [(u - au - bu, h - ah - bh, l - al - bl), (0, au + ah, bu + bl), (0, bu + bh, au + al)]
    return [o for o in out if sum(o)]


@lru_cache(maxsize=None)
def depth(state, total):
    if sum(state) <= 1:
        return 0
    return _best(state, total)[0]


@lru_cache(maxsize=None)
def _best(state, total):
    """(weighings needed, left counts, right counts) for the best next weighing."""
    best = None
    for left, right in splits(*state, total - sum(state)):
        after = outcomes(state, left, right)
        if state in after:
            continue                                  # it could tell nothing
        limit = best[0][0] - 1 if best else 99
        worst = 0
        for o in after:
            worst = max(worst, depth(o, total))
            if worst > limit:
                break
        if worst > limit:
            continue
        score = (worst + 1, max(2 * o[0] + o[1] + o[2] for o in after), sum(left))
        if best is None or score < best[0]:
            best = (score, left, right)
    return best[0][0], best[1], best[2]


def cases(n, kind):
    directions = {"heavy": (1,), "light": (-1,), "either": (1, -1)}[kind]
    return [(s, d) for s in range(n) for d in directions]


def classes(left_cases, total):
    """Samples by what they can still be: (either, heavy, light, good), each a sorted list."""
    seen = {}
    for s, d in left_cases:
        seen.setdefault(s, set()).add(d)
    u = sorted(s for s, ds in seen.items() if len(ds) == 2)
    h = sorted(s for s, ds in seen.items() if ds == {1})
    l = sorted(s for s, ds in seen.items() if ds == {-1})
    good = [s for s in range(total) if s not in seen]
    return u, h, l, good


def state_of(left_cases, total):
    return tuple(len(part) for part in classes(left_cases, total)[:3])


def tip(case, left, right):
    """+1 the left pan goes down, -1 the right pan goes down, 0 level."""
    s, d = case
    return d if s in left else -d if s in right else 0


def weigh(left_cases, left, right, total):
    """(result, the cases still possible) for this weighing: the hardest result that could be true."""
    groups = {}
    for case in left_cases:
        groups.setdefault(tip(case, left, right), []).append(case)
    result = max(groups, key=lambda t: (depth(state_of(groups[t], total), total), len(groups[t]), (-1, 1, 0).index(t)))
    return result, groups[result]


def best_weighing(left_cases, total):
    """(left samples, right samples) of a best next weighing."""
    parts = [list(p) for p in classes(left_cases, total)]
    _, left, right = _best(state_of(left_cases, total), total)
    pans = ([], [])
    for pan, counts in zip(pans, (left, right)):
        for part, count in zip(parts, counts):
            pan.extend(part[:count])
            del part[:count]
    return sorted(pans[0]), sorted(pans[1])
