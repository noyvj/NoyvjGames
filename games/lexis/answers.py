"""Lexis -- the true glosses for planets 4 and 5, and how a written guess is compared with them.

Planet 4's notebook is keyed by number sign (its code letter). Planet 5's is keyed by shape and place:
"r1" is the shape r in front, "r2" the same shape behind. Guesses are free text, so a few ordinary ways of
saying the same thing count as the same guess.
"""

from tally import DIGITS
from turning import BEHIND, FRONT, SHAPES

SAME_AS = {
    "zero": "0", "nothing": "0", "none": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "bring": "add", "more": "add", "plus": "add",
    "take away": "take", "remove": "take", "subtract": "take", "less": "take", "minus": "take",
    "make": "set", "set to": "set", "exactly": "set", "make it": "set",
}

PLACE_KEYS = tuple(shape + place for place in "12" for shape in SHAPES)


def canon(text):
    text = " ".join(str(text).lower().split())
    return SAME_AS.get(text, text)


def tally_truth(form):
    return str(DIGITS[form]) if form in DIGITS else None


def turning_truth(key):
    if key not in PLACE_KEYS:
        return None
    return (FRONT if key[1] == "1" else BEHIND)[key[0]]


def is_right(guess, truth):
    return bool(guess) and truth is not None and canon(guess) == truth


def how_many(entries, forms, truth):
    """How many of the chosen notebook entries are right (never which)."""
    return sum(1 for form in forms if is_right(entries.get(form), truth(form)))
