"""Blueprint Balance: how much each post carries, and every way to lay the beams. Exact fractions, no DOM.

A level has posts (column, limit), roof stones (column, weight), a stock of beam lengths {length: how many}, maybe footings where props may
be raised (column, limit) and `props` of them, and `heavy` (a beam then weighs its own length, half on each end).

A beam (a, b) rests on the posts at columns a and b and passes over any between. Beams never overlap. A stone inside a beam is shared by the
lever rule; a stone right over a post with a beam end goes to that post."""

from fractions import Fraction
from itertools import combinations


def post_limits(level, props):
    """{column: limit} for the standing posts plus the raised props."""
    out = {x: limit for x, limit in level["posts"]}
    footings = {x: limit for x, limit in level.get("footings", ())}
    for x in props:
        out[x] = footings[x]
    return out


def covering(beams, x):
    """The beam that carries a stone at column x: the one it lies inside, else one ending there, else None."""
    for a, b in beams:
        if a < x < b:
            return (a, b)
    for a, b in beams:
        if x in (a, b):
            return (a, b)
    return None


def loads_on(level, beams, props):
    """({column: what that post carries}, [stones with no beam under them])."""
    carried = {x: Fraction(0) for x in post_limits(level, props)}
    loose = []
    for x, weight in level["stones"]:
        beam = covering(beams, x)
        if beam is None:
            loose.append((x, weight))
            continue
        a, b = beam
        carried[a] += Fraction(weight * (b - x), b - a)
        carried[b] += Fraction(weight * (x - a), b - a)
    if level.get("heavy"):
        for a, b in beams:
            carried[a] += Fraction(b - a, 2)
            carried[b] += Fraction(b - a, 2)
    return carried, loose


def peak(level, beams, props):
    """The hardest-working post, as a share of its limit."""
    limits = post_limits(level, props)
    carried, _ = loads_on(level, beams, props)
    return max(carried[x] / limits[x] for x in limits)


def stands(level, beams, props):
    """Every stone rests on a beam and no post is over its limit."""
    limits = post_limits(level, props)
    carried, loose = loads_on(level, beams, props)
    return not loose and all(carried[x] <= limits[x] for x in limits)


def layouts(level, props):
    """Every set of non-overlapping beams the stock allows on these posts (sorted tuples), stones covered or not."""
    columns = sorted(post_limits(level, props))
    stock = {int(k): v for k, v in level["stock"].items()}
    spans = [(a, b) for a, b in combinations(columns, 2) if stock.get(b - a)]
    out = []

    def grow(start, chosen, left):
        out.append(tuple(chosen))
        for i in range(start, len(spans)):
            a, b = spans[i]
            if chosen and a < chosen[-1][1]:
                continue
            if left[b - a]:
                left[b - a] -= 1
                chosen.append((a, b))
                grow(i + 1, chosen, left)
                chosen.pop()
                left[b - a] += 1

    grow(0, [], dict(stock))
    return out


def prop_choices(level):
    footings = [x for x, _ in level.get("footings", ())]
    for count in range(level.get("props", 0) + 1):
        yield from combinations(footings, count)


def solutions(level):
    """Every (beams, props) that stands, sturdiest first (lowest peak, then fewest pieces). Raised props always carry a beam end."""
    found = []
    for props in prop_choices(level):
        for beams in layouts(level, props):
            if any(x not in {e for beam in beams for e in beam} for x in props):
                continue
            if stands(level, beams, props):
                found.append((peak(level, beams, props), len(beams) + len(props), beams, props))
    found.sort()
    return [(beams, props) for _, _, beams, props in found]
