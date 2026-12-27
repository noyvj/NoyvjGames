"""Accounts of one evening, with no DOM. `order` lists the event indices from first to last. A teller is {"name", "habit", "told"}: `told` is the list of
events in the order this teller says them. A habit says how the telling relates to what happened."""

import itertools

HABITS = {
    "true": "tells things in order, but leaves bits out.",
    "run": "tells things in order and never skips anything in the middle.",
    "back": "tells it backwards, latest first.",
    "ending": "starts with the last thing, then goes back and tells the rest in order.",
    "swap": "gets exactly one neighbouring pair the wrong way round.",
    "stray": "puts exactly one thing in the wrong place; the rest is in order.",
    "first": "is only sure of the first thing said; the others come later, in any order.",
    "maybe": "may be the backwards one.",
}


def rising(seq):
    return all(a < b for a, b in zip(seq, seq[1:]))


def fits(habit, seq):
    """Does a telling whose events happened at positions `seq` (in the order told) match the habit?"""
    if habit == "true":
        return rising(seq)
    if habit == "run":
        return all(b == a + 1 for a, b in zip(seq, seq[1:]))
    if habit == "back":
        return rising(seq[::-1])
    if habit == "ending":
        return seq[0] > max(seq[1:]) and rising(seq[1:])
    if habit == "first":
        return seq[0] == min(seq)
    if rising(seq):
        return False
    if habit == "swap":
        return any(rising(seq[:i] + [seq[i + 1], seq[i]] + seq[i + 2:]) for i in range(len(seq) - 1))
    return any(rising(seq[:i] + seq[i + 1:]) for i in range(len(seq)))


def positions(order, teller):
    where = {event: i for i, event in enumerate(order)}
    return [where[event] for event in teller["told"]]


def consistent(level, order):
    """Every account fits its habit. With a doubtful pair, exactly one of the two tells backwards and the other in order."""
    doubtful = []
    for teller in level["tellers"]:
        seq = positions(order, teller)
        if teller["habit"] == "maybe":
            doubtful.append(seq)
        elif not fits(teller["habit"], seq):
            return False
    if not doubtful:
        return True
    a, b = doubtful
    return (fits("back", a) and fits("true", b)) or (fits("true", a) and fits("back", b))


def teller_holds(level, order, index):
    """True or False for one account; a doubtful pair is judged together."""
    teller = level["tellers"][index]
    if teller["habit"] != "maybe":
        return fits(teller["habit"], positions(order, teller))
    pair = [positions(order, t) for t in level["tellers"] if t["habit"] == "maybe"]
    a, b = pair
    return (fits("back", a) and fits("true", b)) or (fits("true", a) and fits("back", b))


def solutions(level, tellers=None, limit=2):
    """Every order of the events that fits all the accounts, at most `limit` of them."""
    probe = level if tellers is None else dict(level, tellers=tellers)
    out = []
    for order in itertools.permutations(range(len(level["events"]))):
        if consistent(probe, list(order)):
            out.append(list(order))
            if len(out) >= limit:
                break
    return out


def habit_words(level, index):
    teller = level["tellers"][index]
    if teller["habit"] != "maybe":
        return HABITS[teller["habit"]]
    other = next(t["name"] for i, t in enumerate(level["tellers"]) if t["habit"] == "maybe" and i != index)
    return "or %s tells it backwards, and the other in order. Nobody remembers which." % other
