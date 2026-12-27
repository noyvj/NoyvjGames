"""Gear Train's mechanics: how a chain of wheels turns. Pure functions, no DOM.

The driver meshes with the first wheel, each wheel's far face meshes with the next one's near face, and the last meshes with the output. A single wheel has one
face used twice (an idler); a double wheel has two faces fixed together and can be flipped. Two faces only mesh when their tooth pitch matches."""

from fractions import Fraction
from itertools import permutations, product

LETTERS = "ABCDEFGH"


def faces(level, item):
    """[(teeth, pitch) near, (teeth, pitch) far] for one placed wheel [index, flipped]."""
    wheel = level["wheels"][item[0]]
    pair = [(t, p) for t, p in zip(wheel["teeth"], wheel["pitch"])]
    if len(pair) == 1:
        return [pair[0], pair[0]]
    return pair[::-1] if item[1] else pair


def meshes(level, train):
    """[(driving face, driven face)] along the whole chain."""
    ends = [(level["driver"], level["pitch"][0])]
    for item in train:
        ends.extend(faces(level, item))
    ends.append((level["output"], level["pitch"][1]))
    return [(ends[i], ends[i + 1]) for i in range(0, len(ends), 2)]


def fits(level, train):
    return all(a[1] == b[1] for a, b in meshes(level, train))


def ratio(level, train):
    """Turns of the output for one turn of the driver."""
    out = Fraction(1)
    for a, b in meshes(level, train):
        out *= Fraction(a[0], b[0])
    return out


def same_way(train):
    """Each mesh turns the direction round."""
    return (len(train) + 1) % 2 == 0


def teeth_used(level, train):
    return sum(sum(level["wheels"][i]["teeth"]) for i, _ in train)


def works(level, train):
    return (len(train) <= level["axles"] and fits(level, train) and ratio(level, train) == Fraction(*level["target"]) and same_way(train) == level["same"]
            and (not level["budget"] or teeth_used(level, train) <= level["budget"]))


def every_train(level, longest):
    count = len(level["wheels"])
    for n in range(0, longest + 1):
        for picks in permutations(range(count), n):
            flips = [(0, 1) if len(set(zip(level["wheels"][i]["teeth"], level["wheels"][i]["pitch"]))) == 2 else (0,) for i in picks]
            for flip in product(*flips):
                yield [[i, f] for i, f in zip(picks, flip)]


def solve(level):
    """The shortest train that works, or None."""
    for train in every_train(level, level["axles"]):
        if works(level, train):
            return train
    return None
