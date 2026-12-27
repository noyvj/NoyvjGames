"""The receiver's sums. No DOM. Two knobs and two needles, everything counted round a ring of 12 steps.

A level's "mix" is [[a, b], [c, d]]: the carrier setting is a*left + b*right and the clarity setting is c*left + d*right. Each mix can be undone
(its determinant shares no factor with 12), so exactly one pair of knob positions fills both needles."""

RING = 12
FULL = 6
NEEDLES = ("Carrier", "Clarity")
KNOBS = ("left", "right")


def around(a, b):
    """The fewest steps between two places on the ring."""
    d = (a - b) % RING
    return min(d, RING - d)


def settings(mix, dials):
    return [(row[0] * dials[0] + row[1] * dials[1]) % RING for row in mix]


def bars(level, dials):
    want = settings(level["mix"], level["target"])
    return [FULL - around(s, w) for s, w in zip(settings(level["mix"], dials), want)]


def lamps(count):
    """A faint station shows only four lamps: all four mean a full needle."""
    return (count + 1) // 2 + (1 if count == FULL else 0)


def shortest(level, dials):
    return sum(around(d, t) for d, t in zip(dials, level["target"]))


def words_for(row):
    parts = []
    for name, times in zip(KNOBS, row):
        if times:
            much = {1: "once", -1: "once, backwards", 2: "twice", -2: "twice, backwards"}.get(times, "%d times" % times)
            parts.append("the %s knob %s" % (name, much))
    return " and ".join(parts)
