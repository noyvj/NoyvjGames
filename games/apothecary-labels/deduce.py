"""Shelf clues with no DOM. Jars stand in a row, numbered from the left. A "ref" names one herb by name, ["n", i], or by what it is used for,
["u", i]. A clue is [kind, ref] plus a colour or smell, or [kind, ref, ref]. `labels` holds the herb index in each jar, or None."""

import itertools

SINGLE = ("colour", "smell", "not_colour", "not_smell")
PAIR = ("left", "next", "apart")
ENDS = ("end", "inner")


def holds(level, labels, clue):
    """True or False once the jars the clue needs are labelled, None while it is still open."""
    kind, jars = clue[0], level["jars"]
    at = labels.index(clue[1][1]) if clue[1][1] in labels else None
    if kind in SINGLE:
        if at is None:
            return None
        same = jars[at][kind.replace("not_", "")] == clue[2]
        return same != kind.startswith("not_")
    if kind in ENDS:
        if at is None:
            return None
        return (at in (0, len(jars) - 1)) == (kind == "end")
    other = labels.index(clue[2][1]) if clue[2][1] in labels else None
    if at is None or other is None:
        return None
    if kind == "left":
        return at < other
    return (abs(at - other) == 1) == (kind == "next")


def solutions(level, clues=None, limit=2):
    """Every full labelling that keeps every clue, at most `limit` of them."""
    clues = level["clues"] if clues is None else clues
    out = []
    for labels in itertools.permutations(range(len(level["jars"]))):
        labels = list(labels)
        if all(holds(level, labels, c) for c in clues):
            out.append(labels)
            if len(out) >= limit:
                break
    return out


def who(level, ref):
    herb = level["herbs"][ref[1]]
    return herb["name"] if ref[0] == "n" else "the herb used for %s" % herb["use"]


def words(level, clue):
    kind, first = clue[0], who(level, clue[1])
    first = first[0].upper() + first[1:]
    if kind == "colour":
        return "%s is in a %s jar." % (first, clue[2])
    if kind == "not_colour":
        return "%s is not in a %s jar." % (first, clue[2])
    if kind == "smell":
        return "%s smells of %s." % (first, clue[2])
    if kind == "not_smell":
        return "%s does not smell of %s." % (first, clue[2])
    if kind == "end":
        return "%s stands at one end of the shelf." % first
    if kind == "inner":
        return "%s does not stand at either end." % first
    second = who(level, clue[2])
    if kind == "left":
        return "%s stands somewhere left of %s." % (first, second)
    if kind == "next":
        return "%s stands right beside %s." % (first, second)
    return "%s does not stand beside %s." % (first, second)
