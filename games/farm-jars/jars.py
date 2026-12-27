"""Pantry Shelves: where a jar can stand, which jars are stuck behind others, and a solver. No DOM, no luck.

A level gives "shelves" [{"h": headroom, "w": columns, "d": rows deep}] and "jars" [{"name", "h": height, "w": columns wide, "week": when it is wanted}].
A place is [shelf, depth, column]; depth 0 is the front. A jar is stuck when a jar in front of any part of it is at least as tall (no reaching over) and
is wanted later (not gone yet)."""


def squares(level, jar, place):
    s, d, c = place
    return [(s, d, c + i) for i in range(level["jars"][jar]["w"])]


def stands(level, jar, place):
    """True when the jar fits that shelf, leaving other jars aside."""
    s, d, c = place
    if not 0 <= s < len(level["shelves"]):
        return False
    shelf = level["shelves"][s]
    return 0 <= d < shelf["d"] and c >= 0 and c + level["jars"][jar]["w"] <= shelf["w"] and level["jars"][jar]["h"] <= shelf["h"]


def places(level, jar):
    return [[s, d, c] for s, shelf in enumerate(level["shelves"]) for d in range(shelf["d"]) for c in range(shelf["w"])
            if stands(level, jar, [s, d, c])]


def blocks(level, front, front_place, back, back_place):
    """True when `front` keeps `back` out of reach."""
    if front_place[0] != back_place[0] or front_place[1] >= back_place[1]:
        return False
    a, b = level["jars"][front], level["jars"][back]
    if front_place[2] + a["w"] <= back_place[2] or back_place[2] + b["w"] <= front_place[2]:
        return False
    return a["h"] >= b["h"] and a["week"] > b["week"]


def clash(level, a, pa, b, pb):
    """True when the two jars cannot both stay: they share a square, or one is stuck behind the other."""
    return bool(set(squares(level, a, pa)) & set(squares(level, b, pb))) or blocks(level, a, pa, b, pb) or blocks(level, b, pb, a, pa)


def solve(level, fixed=None, budget=200000):
    """A place for every jar that keeps `fixed` ({jar: place}), or None (none, or too long to look)."""
    fixed = dict(fixed or {})
    for a in fixed:
        if any(a != b and clash(level, a, fixed[a], b, fixed[b]) for b in fixed):
            return None
    jars = level["jars"]
    order = sorted((i for i in range(len(jars)) if i not in fixed), key=lambda i: (-jars[i]["w"], -jars[i]["h"], jars[i]["week"], i))
    options = {i: places(level, i) for i in order}
    at = dict(fixed)
    steps = [0]

    def walk(k):
        if k == len(order):
            return True
        steps[0] += 1
        if steps[0] > budget:
            return False
        jar = order[k]
        for place in options[jar]:
            if any(clash(level, jar, place, other, where) for other, where in at.items()):
                continue
            at[jar] = place
            # every jar still waiting must keep at least one place
            if all(any(not any(clash(level, later, p, other, where) for other, where in at.items()) for p in options[later]) for later in order[k + 1:]):
                if walk(k + 1):
                    return True
            del at[jar]
        return False

    return [at[i] for i in range(len(jars))] if walk(0) else None
