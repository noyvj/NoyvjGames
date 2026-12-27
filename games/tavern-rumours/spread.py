"""How talk travels, with no DOM. `talks` lists [a, b]: a tells b. A person's kind is "plain", "slow" (waits an extra hour) or "quiet" (never passes
anything on). Each hour everyone who is due tells all their listeners; a listener keeps only the first thing they hear, and if two arrive in the same
hour the juicier one (earlier in the list of rumours) sticks. A clue is ["heard", p, rumour], ["not", p, rumour], ["hour", p, hour] or ["none", p]."""

import itertools


def spread(level, starts):
    """[rumour, hour] for each person, or None for those who hear nothing. `starts` holds the starter of each rumour, or None."""
    people = level["people"]
    heard = [None] * len(people)
    for rumour, person in enumerate(starts):
        if person is not None:
            heard[person] = [rumour, 0]
    last = 0
    for hour in range(1, 4 * len(people)):
        arriving = {}
        for a, b in level["talks"]:
            if heard[a] is None or heard[b] is not None or people[a]["kind"] == "quiet":
                continue
            if heard[a][1] + (2 if people[a]["kind"] == "slow" else 1) != hour:
                continue
            arriving[b] = min(heard[a][0], arriving.get(b, heard[a][0]))
        for person, rumour in arriving.items():
            heard[person] = [rumour, hour]
        if arriving:
            last = hour
        elif hour > last + 2:
            break
    return heard


def keeps(heard, clue):
    kind, got = clue[0], heard[clue[1]]
    if kind == "none":
        return got is None
    if kind == "not":
        return got is None or got[0] != clue[2]
    if got is None:
        return False
    return got[0] == clue[2] if kind == "heard" else got[1] == clue[2]


def fits(level, starts):
    if None in starts or len(set(starts)) != len(starts):
        return False
    heard = spread(level, starts)
    return all(keeps(heard, c) for c in level["clues"])


def solutions(level, clues=None, limit=2):
    """Every way of choosing different starters that keeps every clue, at most `limit` of them."""
    probe = level if clues is None else dict(level, clues=clues)
    out = []
    for starts in itertools.permutations(range(len(level["people"])), len(level["rumours"])):
        if fits(probe, list(starts)):
            out.append(list(starts))
            if len(out) >= limit:
                break
    return out


def words(level, clue):
    name = level["people"][clue[1]]["name"]
    if clue[0] == "none":
        return "%s heard nothing at all." % name
    if clue[0] == "hour":
        return "%s first heard something in hour %d." % (name, clue[2])
    thing = level["rumours"][clue[2]]
    if clue[0] == "heard":
        return "By closing, %s believed %s." % (name, thing)
    return "%s never believed %s." % (name, thing)
