"""Lexis -- the deducibility checker for the Tally language (same guarantee as the others).

A reading is a number of steps per place (base), a way of combining the places, and a value for each of the
five signs (a value is a digit, so below the base; repeats allowed, nobody said the signs differ). It is
consistent when it shows exactly the wall the world showed for every scene. The scenes settle the language
when every consistent reading agrees on EVERY one- and two-sign number.

Enumerating every value assignment would be far too slow for base ten, so signs are filled in one at a time,
in the order the scenes need them, and a branch stops at the first scene it gets wrong.
"""

import itertools
from dataclasses import dataclass

from tally import DIGITS

BASES = (4, 5, 6, 8, 10)
ORDERS = ("small_first", "big_first", "sum")
LETTERS = tuple(DIGITS)


@dataclass(frozen=True)
class Reading:
    base: int
    order: str
    values: tuple    # ((letter, value), ...) in LETTERS order

    def value_of(self, letter):
        return dict(self.values).get(letter)


def evaluate(reading, token):
    """The number this reading makes of `token`."""
    digits = [reading.value_of(c) for c in token]
    if reading.order == "sum":
        return sum(digits)
    if reading.order == "big_first":
        digits = digits[::-1]
    return sum(d * reading.base ** place for place, d in enumerate(digits))


def _fits(base, order, values, scene):
    reading = Reading(base, order, tuple(values.items()))
    return evaluate(reading, scene.token) == scene.after


def consistent_readings(scenes, limit=None):
    """Readings that reproduce every scene. Signs no scene uses are left free, so call `determinate` rather
    than reading every result on a short prefix."""
    out = []
    for base in BASES:
        for order in ORDERS:
            for reading in _search(base, order, {}, list(scenes)):
                out.append(reading)
                if limit and len(out) >= limit:
                    return out
    return out


def _search(base, order, values, scenes):
    if not scenes:
        missing = [c for c in LETTERS if c not in values]
        for rest in itertools.product(range(base), repeat=len(missing)):
            full = dict(values, **dict(zip(missing, rest)))
            yield Reading(base, order, tuple((c, full[c]) for c in LETTERS))
        return
    scene, later = scenes[0], scenes[1:]
    missing = [c for c in dict.fromkeys(scene.token) if c not in values]
    for guess in itertools.product(range(base), repeat=len(missing)):
        trial = dict(values, **dict(zip(missing, guess)))
        if _fits(base, order, trial, scene):
            yield from _search(base, order, trial, later)


def _probe_tokens():
    return list(LETTERS) + [a + b for a in LETTERS for b in LETTERS]


def disagreements(scenes):
    shown = {c for s in scenes for c in s.token}
    unseen = [c for c in LETTERS if c not in shown]
    if unseen:                      # a sign never seen can be anything: not settled
        return unseen
    readings = consistent_readings(scenes)
    if not readings:
        return ["no reading fits these scenes"]
    return [t for t in _probe_tokens() if len({evaluate(r, t) for r in readings}) > 1]


def determinate(scenes):
    return not disagreements(scenes)
