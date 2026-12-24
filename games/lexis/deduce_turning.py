"""Lexis -- the deducibility checker for the Turning language (same guarantee as the others).

The player is assumed to know planet 4's numbers. The unknowns are what each of the three shapes means in
front and what it means behind: each of those six places may hold any of the six meanings (three things,
three actions), so "a shape means the same wherever it sits" and "what happens comes first" are both
readings the scenes must rule out. A sign does something only when its two places give one thing and one
action. The scenes settle the language when every consistent reading does the same to EVERY one of the nine
signs, including the four never shown.
"""

import itertools
from dataclasses import dataclass

from tally import number_of
from turning import ACTIONS, SHAPES, THINGS, Store, all_signs, apply

MEANINGS = THINGS + ACTIONS


@dataclass(frozen=True)
class Reading:
    front: tuple     # meaning of each shape in front, in SHAPES order
    behind: tuple    # meaning of each shape behind

    def read(self, sign):
        """(thing, action) this reading makes of a two-shape sign, or None."""
        first, second = self.front[SHAPES.index(sign[0])], self.behind[SHAPES.index(sign[1])]
        if first in THINGS and second in ACTIONS:
            return first, second
        if first in ACTIONS and second in THINGS:
            return second, first
        return None


def all_readings():
    for meanings in itertools.product(MEANINGS, repeat=2 * len(SHAPES)):
        yield Reading(meanings[:len(SHAPES)], meanings[len(SHAPES):])


def evaluate(reading, message, store):
    sign, number = message.split()
    said = reading.read(sign)
    return store if said is None else apply(store, said[0], said[1], number_of(number))


def consistent_readings(scenes):
    return [r for r in all_readings() if all(evaluate(r, s.message, s.before) == s.after for s in scenes)]


def disagreements(scenes):
    if not {s.message[0] for s in scenes} >= set(SHAPES) or not {s.message[1] for s in scenes} >= set(SHAPES):
        return ["a shape has not been seen in both places"]
    readings = consistent_readings(scenes)
    if not readings:
        return ["no reading fits these scenes"]
    start = Store((("water", 6), ("grain", 7), ("fire", 8)))
    return [sign for sign in all_signs() if len({evaluate(r, f"{sign} e", start) for r in readings}) > 1]


def determinate(scenes):
    return not disagreements(scenes)
