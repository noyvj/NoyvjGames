"""Remarks and speaking habits, with no DOM. Every habit can be read off the words themselves. `who` holds the speaker index of each remark, in the
order the remarks were heard, or None. A clue is ["always", speaker, feature], ["never", speaker, feature], ["before", speaker, speaker],
["next", speaker, speaker] or ["either", clue, clue] (exactly one of the two is so)."""

import itertools
import re

NUMBERS = {"two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen",
           "twenty", "forty", "hundred", "dozen", "half"}
SELF = {"i", "me", "my", "mine", "i'm", "i've", "i'll", "i'd"}
YOU = {"you", "your", "you're", "you've", "you'll", "yours"}
ANIMALS = {"goat", "goats", "dog", "dogs", "cat", "cats", "hen", "hens", "goose", "geese", "pig", "ox", "crow", "heron", "fox", "bees", "mule", "sheep", "owl", "pike"}
FOOD = {"bread", "stew", "soup", "cheese", "pie", "cider", "ale", "apple", "apples", "porridge", "honey", "loaf", "broth", "turnip", "turnips", "salt"}
WEATHER = {"rain", "snow", "wind", "fog", "frost", "sun", "storm", "thaw", "clouds", "hail"}
SHORT_WORDS = 5

FEATURES = {
    "question": ("always asks a question", "never asks a question"),
    "number": ("always gets a number in", "never mentions a number"),
    "self": ("always brings themself into it (I, me or my)", "never says I, me or my"),
    "you": ("always speaks of you or your", "never says you or your"),
    "animal": ("always brings up an animal", "never mentions an animal"),
    "food": ("always mentions food or drink", "never mentions food or drink"),
    "weather": ("always mentions the weather", "never mentions the weather"),
    "short": ("always says five words or fewer", "always says more than five words"),
    "mind": ("always ends with the word mind", "never ends with the word mind"),
}


def tokens(text):
    words = [w.strip("'") for w in re.findall(r"[a-z']+|\d+", text.lower().replace("\u2019", "'"))]
    return [w[:-2] if w.endswith("'s") else w for w in words]        # "cider's" mentions cider


def features(text):
    words = tokens(text)
    found = set()
    if text.rstrip().endswith("?"):
        found.add("question")
    if NUMBERS.intersection(words) or any(w.isdigit() for w in words):
        found.add("number")
    for name, group in (("self", SELF), ("you", YOU), ("animal", ANIMALS), ("food", FOOD), ("weather", WEATHER)):
        if group.intersection(words):
            found.add(name)
    if len(words) <= SHORT_WORDS:
        found.add("short")
    if words and words[-1] == "mind":
        found.add("mind")
    return found


def holds(level, who, clue):
    """True or False once the remarks the clue needs have a speaker, None while it is still open."""
    kind = clue[0]
    if kind == "either":
        first, second = holds(level, who, clue[1]), holds(level, who, clue[2])
        if first is None or second is None:
            return None
        return first != second
    at = who.index(clue[1]) if clue[1] in who else None
    if at is None:
        return None
    if kind in ("always", "never"):
        return (clue[2] in features(level["remarks"][at])) == (kind == "always")
    other = who.index(clue[2]) if clue[2] in who else None
    if other is None:
        return None
    return at < other if kind == "before" else other == at + 1


def solutions(level, clues=None, limit=2):
    """Every way of giving each remark its own speaker that keeps every clue, at most `limit` of them."""
    clues = level["clues"] if clues is None else clues
    out = []
    for who in itertools.permutations(range(len(level["speakers"]))):
        who = list(who)
        if all(holds(level, who, c) for c in clues):
            out.append(who)
            if len(out) >= limit:
                break
    return out


def words(level, clue):
    kind = clue[0]
    if kind == "either":
        return "Exactly one of these is so: %s Or: %s" % (words(level, clue[1]), words(level, clue[2]))
    name = level["speakers"][clue[1]]
    if kind in ("always", "never"):
        return "%s %s." % (name, FEATURES[clue[2]][kind == "never"])
    other = level["speakers"][clue[2]]
    if kind == "before":
        return "%s spoke earlier than %s." % (name, other)
    return "%s spoke straight after %s." % (other, name)
