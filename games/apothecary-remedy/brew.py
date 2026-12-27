"""The remedy clues with no DOM. A brew is one thing per slot. Every ingredient is made up, with a warmth (warm or cool), mostly a taste, and a kind.

A clue is one of: ["has", x] ["no", x] ["one_of", x, y] ["needs", x, y] (if x goes in, so does y) ["never", x, y] (not both)
["slot", slot, fact] ["not_fact", fact] ["count", fact, n] ["same", slot, slot] / ["differ", slot, slot] (by warmth)
["like", level id, slot] (as that brew, but that slot differs) ["share", level id, n] (exactly n things the same as in that brew)."""

import itertools

SLOT_NAMES = {"base": "base", "leaf": "leaf", "root": "root", "finish": "method", "pinch": "last pinch"}
# name: (slot, warmth, taste)
THINGS_IN_JARS = {
    "moon water": ("base", "cool", "mild"), "ember cider": ("base", "warm", "sharp"), "honeyed water": ("base", "warm", "sweet"),
    "ash tea": ("base", "cool", "bitter"),
    "lampmoss": ("leaf", "warm", "mild"), "bell-leaf": ("leaf", "cool", "bitter"), "frostfern": ("leaf", "cool", "sharp"),
    "sunsprig": ("leaf", "warm", "sweet"), "quietmint": ("leaf", "cool", "sweet"),
    "sootroot": ("root", "warm", "bitter"), "pale tuber": ("root", "cool", "mild"), "emberknot": ("root", "warm", "sharp"),
    "sugarstem": ("root", "cool", "sweet"),
    "steeped": ("finish", "warm", ""), "simmered": ("finish", "warm", ""), "stirred cold": ("finish", "cool", ""),
    "left overnight": ("finish", "cool", ""),
    "honeycomb": ("pinch", "warm", "sweet"), "cloud salt": ("pinch", "cool", "sharp"), "bramble syrup": ("pinch", "cool", "sweet"),
    "smoke sugar": ("pinch", "warm", "bitter"),
}
WARMTH, TASTES = ("warm", "cool"), ("sweet", "bitter", "sharp", "mild")


def facts(name):
    _, warmth, taste = THINGS_IN_JARS[name]
    return (warmth, taste) if taste else (warmth,)


def keys(level):
    return [s["key"] for s in level["slots"]]


def recipe(level, picks):
    """{slot: name or None} from the list of chosen numbers."""
    return {s["key"]: None if i is None else s["items"][i] for s, i in zip(level["slots"], picks)}


def holds(clue, brew, earlier):
    """Whether a complete brew keeps the clue. `earlier` maps a level id to that level's brew."""
    kind, chosen = clue[0], set(brew.values())
    if kind == "has":
        return clue[1] in chosen
    if kind == "no":
        return clue[1] not in chosen
    if kind == "one_of":
        return (clue[1] in chosen) != (clue[2] in chosen)
    if kind == "needs":
        return clue[1] not in chosen or clue[2] in chosen
    if kind == "never":
        return not (clue[1] in chosen and clue[2] in chosen)
    if kind == "slot":
        return clue[2] in facts(brew[clue[1]])
    if kind == "not_fact":
        return all(clue[1] not in facts(n) for n in chosen)
    if kind == "count":
        return sum(clue[1] in facts(n) for n in chosen) == clue[2]
    if kind in ("same", "differ"):
        return (facts(brew[clue[1]])[0] == facts(brew[clue[2]])[0]) == (kind == "same")
    other = earlier[clue[1]]
    if kind == "like":
        return all((brew[s] == n) != (s == clue[2]) for s, n in other.items())
    return sum(brew.get(s) == n for s, n in other.items()) == clue[2]


def every_brew(level):
    """(numbers, brew) for every way of filling the slots."""
    for picks in itertools.product(*[range(len(s["items"])) for s in level["slots"]]):
        yield list(picks), recipe(level, picks)


def solutions(level, earlier, clues=None, limit=2):
    clues = [c["c"] for c in level["clues"]] if clues is None else clues
    out = []
    for picks, brew in every_brew(level):
        if all(holds(c, brew, earlier) for c in clues):
            out.append(picks)
            if len(out) >= limit:
                break
    return out


def recipe_words(brew):
    parts = [brew[k] for k in ("base", "leaf", "root") if k in brew]
    text = ", ".join(parts[:-1]) + " and " + parts[-1]
    if "finish" in brew:
        text += ", " + brew["finish"]
    if "pinch" in brew:
        text += ", with a pinch of " + brew["pinch"]
    return text


# a method is something done to the brew, not something in it, so it reads differently
METHOD_NOUNS = {"steeped": "steeping", "simmered": "simmering", "stirred cold": "cold stirring", "left overnight": "an overnight rest"}


def told(name):
    return "it is %s" % name if name in METHOD_NOUNS else "%s is in it" % name


def words(clue, earlier, names):
    """A clue in a sentence. `names` maps a level id to its brew's name."""
    kind = clue[0]
    if kind == "has":
        return "It is %s." % clue[1] if clue[1] in METHOD_NOUNS else "There is %s in it." % clue[1]
    if kind == "no":
        return "It is not %s." % clue[1] if clue[1] in METHOD_NOUNS else "There is no %s in it." % clue[1]
    if kind == "one_of":
        return "Either %s or %s: never both and never neither." % (told(clue[1]), told(clue[2]))
    if kind == "needs":
        return "If %s, then %s too." % (told(clue[1]), told(clue[2]))
    if kind == "never":
        a, b = (METHOD_NOUNS.get(n, n) for n in clue[1:3])
        return "%s and %s never go together." % (a[0].upper() + a[1:], b)
    if kind == "slot":
        return "The %s is something %s." % (SLOT_NAMES[clue[1]], clue[2])
    if kind == "not_fact":
        return "No part of it is %s." % clue[1]
    if kind == "count":
        number = ["none", "one", "two", "three", "four", "five"][clue[2]]
        return "Exactly %s of its parts %s %s." % (number, "is" if clue[2] == 1 else "are", clue[1])
    if kind in ("same", "differ"):
        return "The %s and the %s are %s in warmth." % (SLOT_NAMES[clue[1]], SLOT_NAMES[clue[2]], "alike" if kind == "same" else "unlike")
    other = "the %s (%s)" % (names[clue[1]], recipe_words(earlier[clue[1]]))
    if kind == "like":
        return "Make it just as %s, but with a different %s." % (other, SLOT_NAMES[clue[2]])
    number = ["nothing", "one thing", "two things", "three things", "four things"][clue[2]]
    return "It shares exactly %s with %s." % (number, other)
