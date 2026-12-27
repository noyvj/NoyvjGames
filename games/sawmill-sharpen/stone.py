"""Sharpening's whetstone and solver. Pure Python, no DOM, no clock, no luck.

A blade has one or two hidden true angles. Touching it to the stone at a setting gives sparks: a strength band 0 to 5 (5 is true) for how far off
the setting is, and on some blades a lean (-1 too shallow, +1 too steep). Blades with one shared gauge add the distances of their dials."""

from itertools import product

LIMITS = (0, 2, 4, 7, 11)          # furthest distance still in band 5, 4, 3, 2, 1; beyond the last is band 0


def band(distance):
    for i, limit in enumerate(LIMITS):
        if distance <= limit:
            return 5 - i
    return 0


def read(blade, setting, target):
    """((band, lean), ...): one pair per gauge."""
    if blade["joint"]:
        return ((band(sum(abs(s - t) for s, t in zip(setting, target))), 0),)
    out = []
    for s, t in zip(setting, target):
        lean = (s > t) - (s < t) if blade["lean"] else 0
        out.append((band(abs(s - t)), lean))
    return tuple(out)


def true(reading):
    return all(b == 5 for b, _ in reading)


def every(blade):
    return [tuple(v) for v in product(*(range(d[1], d[2] + 1) for d in blade["dials"]))]


def fitting(blade, touches, target):
    """The settings still possible after these touches."""
    seen = [(tuple(t), read(blade, t, target)) for t in touches]
    return [c for c in every(blade) if all(read(blade, s, c) == r for s, r in seen)]


def best_touch(blade, candidates):
    """The setting that leaves the fewest possibilities in the worst case; a possible answer wins a tie, then the middle one."""
    if len(candidates) <= 2:
        return candidates[0]
    possible = set(candidates)
    middle = [sum(c[i] for c in candidates) / len(candidates) for i in range(len(candidates[0]))]
    best, pick = None, None
    for guess in every(blade):
        groups = {}
        for c in candidates:
            reading = read(blade, guess, c)
            groups[reading] = groups.get(reading, 0) + 1
        rank = (max(groups.values()), guess not in possible, sum(abs(g - m) for g, m in zip(guess, middle)), guess)
        if best is None or rank < best:
            best, pick = rank, guess
    return pick


def worst(blade, candidates=None, known=None):
    """The most touches the strategy of best_touch ever needs, over every target still possible."""
    candidates = every(blade) if candidates is None else candidates
    known = {} if known is None else known
    key = tuple(candidates)
    if key not in known:
        guess = best_touch(blade, candidates)
        groups = {}
        for c in candidates:
            groups.setdefault(read(blade, guess, c), []).append(c)
        known[key] = 1 + max((0 if true(r) else worst(blade, g, known) for r, g in groups.items()), default=0)
    return known[key]


def finish(blade, touches, target):
    """The touches still to make, ending on the true setting."""
    made = [list(t) for t in touches]
    out = []
    while not made or tuple(made[-1]) != tuple(target):
        nxt = list(best_touch(blade, fitting(blade, made, target)))
        made.append(nxt)
        out.append(nxt)
    return out
