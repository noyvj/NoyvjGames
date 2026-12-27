"""The dish and the sky. No DOM. The sky is 8 directions round (0 is north) and 4 heights (0 is low). A plan is a string with one letter per beat:
L and R turn a step round, U and D a step up or down, H holds still. The dish turns first and then listens, so it hears a source when it is
on the source's place at that beat."""

AROUND = 8
HEIGHTS = 4
DIRECTIONS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
WAYS = "HLRUD"
WAY_WORDS = {"H": "hold", "L": "left", "R": "right", "U": "up", "D": "down"}
_STEP = {"H": (0, 0), "L": (-1, 0), "R": (1, 0), "U": (0, 1), "D": (0, -1)}


def place(spot):
    return "%s %d" % (DIRECTIONS[spot[0]], spot[1] + 1)


def step(level, state, way):
    """The dish after one beat, as (around, height, twist), or why it cannot turn that way."""
    turn, lift = _STEP[way]
    around, height, twist = state[0] + turn, state[1] + lift, state[2] + turn
    if not 0 <= height < HEIGHTS:
        return "The dish is already as %s as it goes." % ("high" if lift > 0 else "low")
    cable = level.get("cable")
    if cable is not None and abs(twist) > cable:
        return "The cable would twist too far: %d steps either way is the limit." % cable
    around %= AROUND
    if [around, height] in level.get("ridge", []):
        return "The ridge is in the way at %s." % place((around, height))
    return (around, height, twist)


def start_state(level):
    return (level["start"][0], level["start"][1], 0)


def path(level, plan):
    """The dish's state after each beat of `plan`, or None when some step is not possible."""
    state, out = start_state(level), []
    for way in plan:
        state = step(level, state, way) if way in _STEP else ""
        if isinstance(state, str):
            return None
        out.append(state)
    return out


def beats(level):
    return len(level["tracks"][0])


def wanted(level, beat):
    """Where the dish must be at beat number `beat` (from 1), or None when nothing needs catching then."""
    which = level["windows"].get(str(beat))
    return None if which is None else tuple(level["tracks"][which][beat - 1])


def caught(level, state, beat):
    spot = wanted(level, beat)
    return spot is None or (state[0], state[1]) == spot


def best(level, prefix=""):
    """The plan with the fewest turns that begins with `prefix` and catches everything, or None."""
    steps = path(level, prefix)
    if steps is None or any(not caught(level, s, i + 1) for i, s in enumerate(steps)):
        return None
    total, memo = beats(level), {}

    def rest(state, beat):
        if beat > total:
            return 0, ""
        key = (state, beat)
        if key not in memo:
            found = None
            for way in WAYS:
                after = step(level, state, way)
                if isinstance(after, str) or not caught(level, after, beat):
                    continue
                tail = rest(after, beat + 1)
                if tail is not None:
                    cost = tail[0] + (way != "H")
                    if found is None or cost < found[0]:
                        found = (cost, way + tail[1])
            memo[key] = found
        return memo[key]

    tail = rest(steps[-1] if steps else start_state(level), len(prefix) + 1)
    return None if tail is None else prefix + tail[1]


def turns(plan):
    return sum(1 for way in plan if way != "H")
