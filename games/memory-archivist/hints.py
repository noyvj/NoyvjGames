"""Memory Archivist -- words about a memory: what clashes in the strip, and the three rungs of suggestions. All of it is read
from the rules and from where the scraps lie now."""

import rules


def quote(memory, k, size=46):
    text = memory.scraps[k]["text"].rstrip(".")
    if len(text) > size:
        text = text[:size].rsplit(" ", 1)[0].rstrip(" ,.:;") + "..."
    return "\"%s\"" % text


def clashes(memory, slots, level):
    """Sentences about neighbouring (or, on easy, any) scraps that cannot both stand where they are. Hard says nothing."""
    if level == "hard":
        return []
    out = []
    n = memory.n
    follow = {b: a for a, b in memory.follows()}
    for i in range(n):
        for j in range(i + 1, n):
            a, b = slots[i], slots[j]
            if a is None or b is None or (level != "easy" and j != i + 1):
                continue
            why = memory.direct(b, a)
            if why:
                out.append("Slots %d and %d are the wrong way round: %s." % (i + 1, j + 1, why))
    for i in range(1, n):
        before, here = slots[i - 1], slots[i]
        if here in follow and before is not None and before != follow[here]:
            out.append("Slot %d comes just after a different scrap than the one in slot %d." % (i + 1, i))
    if level == "easy":
        order = [k for k in slots if k is not None]
        for key, _sides in memory.undirected():
            if memory._returns(order, key):
                out.append("%s changes only once, but these lines go back and forth." % memory.tracks[key].label)
    return out[:4]


def why_pair(memory, a, b):
    """Why scrap a stands somewhere before scrap b."""
    why = memory.direct(a, b)
    if why:
        return why
    x, y = memory.scraps[a]["tracks"], memory.scraps[b]["tracks"]
    for key, track in memory.tracks.items():
        if not track.directed and key in x and key in y and x[key] != y[key]:
            return "%s changes only once, and other clues already put a %s line before a %s one" % (
                track.label.lower() if key not in rules.PEOPLE else track.label, rules.pretty(x[key]), rules.pretty(y[key]))
    return "they belong next to each other"


def nudge(memory, slots):
    """The pair of true neighbours most worth knowing about, in words."""
    sol = memory.solution
    where = {k: i for i, k in enumerate(slots) if k is not None}
    pairs = [(sol[i], sol[i + 1]) for i in range(memory.n - 1)]

    def rank(pair):
        a, b = pair
        if a in where and b in where:
            if where[a] > where[b]:
                return 0
            return 3 if where[b] == where[a] + 1 else 1
        return 2

    a, b = sorted(pairs, key=lambda p: (rank(p), 0 if memory.direct(*p) else 1))[0]
    return "%s goes before %s, because %s." % (quote(memory, a), quote(memory, b), why_pair(memory, a, b))


def view(memory, slots, rung, restored):
    out = {"rung": rung, "nudge": "", "hint": "", "answer": "", "ghost": None}
    if restored or not rung:
        return out
    out["nudge"] = nudge(memory, slots)
    if rung >= 2:
        for i, k in enumerate(memory.solution):
            if slots[i] != k:
                out["hint"] = "Slot %d holds %s" % (i + 1, quote(memory, k))
                out["ghost"] = {"slot": i, "key": k}
                break
    if rung >= 3:
        out["answer"] = "The whole order: " + " then ".join("%d. %s" % (i + 1, quote(memory, k, 30)) for i, k in enumerate(memory.solution))
    return out
