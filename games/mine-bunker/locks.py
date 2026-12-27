"""Sealed Doors' locks and their solvers. Pure Python, no DOM, no clock, no luck.

Four kinds of lock. Each solver tries every possibility, so a door with one answer is proved to have one answer."""

from itertools import combinations, permutations

# ---- shape code: deduce the code from earlier tries -----------------------------------------------------------------------------------------------------


def feedback(code, attempt):
    """(shapes in the right place, right shapes in the wrong place). Codes never repeat a shape."""
    place = sum(a == b for a, b in zip(code, attempt))
    return place, len(set(code) & set(attempt)) - place


def codes(symbols, slots, clues, limit=2):
    out = []
    for code in permutations(range(symbols), slots):
        if all(feedback(code, c["code"]) == (c["place"], c["other"]) for c in clues):
            out.append(list(code))
            if len(out) >= limit:
                break
    return out


# ---- shelf order: put things in order from the notes -----------------------------------------------------------------------------------------------------


def holds(order, clue):
    """Whether an order (a list of item numbers, left to right) fits one note."""
    kind, a = clue[0], clue[1]
    at = order.index(a)
    if kind == "end":
        return at in (0, len(order) - 1)
    if kind == "at":
        return at == clue[2]
    other = order.index(clue[2])
    if kind == "left":
        return at < other
    if kind == "beside":
        return abs(at - other) == 1
    if kind == "apart":
        return abs(at - other) != 1
    return abs(at - other) == 2                  # "between": exactly one thing between them


def orders(items, clues, limit=2):
    out = []
    for order in permutations(range(items)):
        if all(holds(order, c) for c in clues):
            out.append(list(order))
            if len(out) >= limit:
                break
    return out


# ---- lever bank: light every lamp ------------------------------------------------------------------------------------------------------------------------


def lamps_after(start, levers, pressed):
    state = start
    for i in pressed:
        state ^= levers[i]
    return state


def fewest_levers(state, levers, lamps):
    """The smallest set of levers that lights every lamp from `state`, or None. A lever pulled twice does nothing, so sets are enough."""
    full = (1 << lamps) - 1
    for size in range(len(levers) + 1):
        for pressed in combinations(range(len(levers)), size):
            if lamps_after(state, levers, pressed) == full:
                return list(pressed)
    return None


# ---- number plates: carry the pattern on ------------------------------------------------------------------------------------------------------------------


def continuations(shown, more=2):
    """Every way the next `more` plates could go under the rules the game lists (each result a tuple). One result means the pattern is unambiguous."""
    total, out = len(shown) + more, set()

    def keep(seq):
        if seq[:len(shown)] == list(shown):
            out.add(tuple(seq[len(shown):]))

    def build(first, step):
        seq = list(first)
        while len(seq) < total:
            seq.append(step(seq))
        keep(seq)

    a, b, c = shown[0], shown[1], shown[2]
    build([a], lambda s: s[-1] + (b - a))                                                  # the same step each time
    build([a, b], lambda s: s[-1] + (s[-1] - s[-2]) + ((c - b) - (b - a)))                 # a step that grows or shrinks steadily
    for times in range(2, 6):                                                              # times a number, then add one
        build([a], lambda s, k=times, m=b - times * a: s[-1] * k + m)
    build([a, b], lambda s: s[-1] + s[-2] + (c - b - a))                                   # the two before, plus a number
    build([a, b], lambda s: s[-2] + (s[-2] - s[-4] if len(s) >= 4 else c - a if len(s) == 2 else shown[3] - b))   # two patterns taking turns
    return out
