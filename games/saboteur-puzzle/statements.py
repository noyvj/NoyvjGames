"""Saboteur Puzzle -- the closed set of statement forms: how each reads in words and whether it is true of a world.

A statement is a list [speaker, form, ...args]; people, rooms and shifts are indexes into the case. A log fact is the same without the speaker
(["in", p, r, s] or ["count", r, s, n]).
  in p r s / notin p r s      p was (not) in room r during shift s
  with p q s / apart p q s    p and q were (not) in the same room
  saw p q r                   p was in room r at the same time as q (p is always the speaker)
  count r s n                 exactly n crew were in room r
  shorter k t / taller k t    whoever did failure k is shorter / taller than t
"""

from crew import CREW, FAILURES, ROOMS, SHIFT_NAMES

NUMBER_WORDS = ("Nobody", "one", "two", "three", "four", "five", "six", "seven", "eight")
ROOM_FORMS = ("in", "notin", "saw", "count")


def room_of(form):
    """The room index a literal names, or None."""
    kind = form[0]
    if kind in ("in", "notin"):
        return form[2]
    if kind == "saw":
        return form[3]
    if kind == "count":
        return form[1]
    return None


def truth(case, form, world, culprits):
    """Is the literal true when positions are world[p][s] and culprits[k] did failure k?"""
    kind = form[0]
    if kind == "in":
        return world[form[1]][form[3]] == form[2]
    if kind == "notin":
        return world[form[1]][form[3]] != form[2]
    if kind == "with":
        return world[form[1]][form[3]] == world[form[2]][form[3]]
    if kind == "apart":
        return world[form[1]][form[3]] != world[form[2]][form[3]]
    if kind == "saw":
        p, q, r = form[1], form[2], form[3]
        return any(world[p][s] == r and world[q][s] == r for s in range(len(world[p])))
    if kind == "count":
        return sum(1 for spots in world if spots[form[2]] == form[1]) == form[3]
    height = [CREW[c]["height"] for c in case["crew"]]
    mine, theirs = height[culprits[form[1]]], height[form[2]]
    return mine < theirs if kind == "shorter" else mine > theirs


def _name(case, p, speaker, me="I"):
    return me if p == speaker else CREW[case["crew"][p]]["name"]


def _room(case, r):
    return ROOMS[case["rooms"][r]]


def _when(case, s):
    return "" if case["shifts"] == 1 else " during the %s shift" % SHIFT_NAMES[case["shifts"]][s]


def text(case, form, speaker=None):
    """The literal in plain words. `speaker` is the index of whoever says it (None for the log)."""
    kind = form[0]
    if kind in ("in", "notin"):
        who = _name(case, form[1], speaker)
        return "%s %s in the %s%s." % (who, "was" if kind == "in" else "was not", _room(case, form[2]), _when(case, form[3]))
    if kind in ("with", "apart"):
        p, q, s = form[1], form[2], form[3]
        if speaker in (p, q):
            other = _name(case, q if speaker == p else p, speaker)
            words = "I was with %s" % other if kind == "with" else "I was not in the same room as %s" % other
        else:
            words = "%s and %s were %sin the same room" % (_name(case, p, speaker), _name(case, q, speaker), "" if kind == "with" else "not ")
        return words + _when(case, s) + "."
    if kind == "saw":
        return "I saw %s in the %s." % (_name(case, form[2], speaker, "myself"), _room(case, form[3]))
    if kind == "count":
        r, s, n = form[1], form[2], form[3]
        if n == 0:
            return "Nobody was in the %s%s." % (_room(case, r), _when(case, s))
        return "Exactly %s of us %s in the %s%s." % (NUMBER_WORDS[n], "was" if n == 1 else "were", _room(case, r), _when(case, s))
    verb = FAILURES[case["failures"][form[1]]][2]
    return "Whoever %s is %s than %s." % (verb, kind, _name(case, form[2], speaker, "me"))


def log_text(case, fact):
    if fact[0] == "in":
        return "Badge: %s was in the %s%s." % (_name(case, fact[1], None), _room(case, fact[2]), _when(case, fact[3]))
    r, s, n = fact[1], fact[2], fact[3]
    if n == 0:
        return "Door sensor: the %s stayed empty%s." % (_room(case, r), _when(case, s))
    return "Door sensor: %s in the %s%s." % ("one person was" if n == 1 else "%s people were" % NUMBER_WORDS[n], _room(case, r), _when(case, s))
