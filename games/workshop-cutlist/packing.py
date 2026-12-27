"""Cut List: can the ordered planks be cut from the yard, and how little timber need be felled? Exhaustive search, no DOM.

The yard is a list of logs, each a list of clear segments (a knot splits a log in two). Every segment has a slot number, counted along
the whole yard. A segment holds pieces whose lengths, plus one saw cut (`kerf`) between neighbours, fit its length."""


def segments(level):
    """[(log index, length)] in slot order."""
    return [(i, length) for i, log in enumerate(level["yard"]) for length in log]


def used_length(pieces, kerf):
    return sum(pieces) + kerf * max(0, len(pieces) - 1)


def felled(level, cuts):
    """The whole length of every log that has at least one piece cut from it."""
    slots = segments(level)
    touched = {slots[s][0] for s, pieces in enumerate(cuts) if pieces}
    return sum(sum(level["yard"][i]) for i in touched)


def fits(level, cuts):
    slots = segments(level)
    return all(used_length(pieces, level["kerf"]) <= slots[s][1] for s, pieces in enumerate(cuts))


def remaining(level, cuts):
    """The ordered pieces not yet cut, longest first; None if something was cut that was never ordered."""
    left = list(level["order"])
    for pieces in cuts:
        for p in pieces:
            if p not in left:
                return None
            left.remove(p)
    return sorted(left, reverse=True)


def best(level, fixed=None):
    """(timber felled, cuts) for the cheapest way to finish from `fixed` cuts, or None if the order cannot be finished."""
    slots = segments(level)
    kerf = level["kerf"]
    cuts = [list(p) for p in fixed] if fixed else [[] for _ in slots]
    left = remaining(level, cuts)
    if left is None or not fits(level, cuts):
        return None
    room = [length - used_length(cuts[s], kerf) - (kerf if cuts[s] else 0) for s, (_, length) in enumerate(slots)]
    count = [len(c) for c in cuts]
    open_logs = [0] * len(level["yard"])
    for s, (log, _) in enumerate(slots):
        open_logs[log] += count[s]
    lengths = [sum(log) for log in level["yard"]]
    found = [None]

    def place(i, cost):
        if found[0] is not None and cost >= found[0][0]:
            return
        if i == len(left):
            found[0] = (cost, [list(c) for c in cuts])
            return
        piece, seen = left[i], set()
        for s, (log, length) in enumerate(slots):
            if room[s] < piece:
                continue
            kind = (room[s], count[s] == 0, open_logs[log] == 0, tuple(level["yard"][log]) if open_logs[log] == 0 else log)
            if kind in seen:                      # two untouched logs of one shape are the same choice
                continue
            seen.add(kind)
            extra = lengths[log] if open_logs[log] == 0 else 0
            cuts[s].append(piece)
            room[s] -= piece + kerf
            count[s] += 1
            open_logs[log] += 1
            place(i + 1, cost + extra)
            cuts[s].pop()
            room[s] += piece + kerf
            count[s] -= 1
            open_logs[log] -= 1

    place(0, felled(level, cuts))
    return found[0]
