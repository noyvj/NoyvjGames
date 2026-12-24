"""Lexis -- rung 5: the Turning language (planet 5).

A sign is two shapes, and WHERE a shape sits changes what it means: in front it names a thing, behind it
says what happens to that thing. The same three shapes do both jobs. A number sign from planet 4 follows:

    "rr ec"   the shape r in front (water), the shape r behind (add), then a number

In front: r water, s grain, v fire.   Behind: r add, s take away, v set to exactly that many.

The store holds counts of the three things, at most 24 each. Signals the language cannot say are answered
in-world and change nothing.
"""

from dataclasses import dataclass

from tally import WALL_TILES, number_of

FRONT = {"r": "water", "s": "grain", "v": "fire"}
BEHIND = {"r": "add", "s": "take", "v": "set"}
SHAPES = tuple(FRONT)
THINGS = tuple(FRONT.values())
ACTIONS = tuple(BEHIND.values())
MAX_HELD = WALL_TILES - 1


@dataclass(frozen=True)
class Store:
    items: tuple = ()     # ((thing, count), ...) in the order things first arrived

    def count(self, thing):
        return dict(self.items).get(thing, 0)

    def with_count(self, thing, count):
        count = max(0, min(count, MAX_HELD))
        if thing in dict(self.items):
            rows = [(t, count if t == thing else c) for t, c in self.items]
        else:
            rows = list(self.items) + [(thing, count)]
        return Store(tuple((t, c) for t, c in rows if c > 0))

    def to_dict(self):
        return {"items": [{"label": t, "count": c} for t, c in self.items]}


def describe_store(store):
    if not store.items:
        return "The store is empty."
    return "In the store: " + ", ".join(f"{c} {t}" for t, c in store.items) + "."


def apply(store, thing, action, amount):
    have = store.count(thing)
    after = {"add": have + amount, "take": have - amount, "set": amount}[action]
    return store.with_count(thing, after)


@dataclass(frozen=True)
class Reaction:
    understood: bool
    store: Store
    text: str
    reason: str = ""


def react(message, store):
    tokens = message.split()
    if not tokens:
        return Reaction(False, store, "Nothing was sent. The store stays as it is.", "silence")
    sign = tokens[0]
    if len(sign) != 2 or any(c not in FRONT for c in sign):
        return Reaction(False, store, "The station waits for a sign of two shapes first.", "shape")
    if len(tokens) == 1:
        return Reaction(False, store, "The station knows the sign but waits for a number after it.", "needs_number")
    amount = number_of(tokens[1])
    if amount is None or len(tokens) > 2:
        return Reaction(False, store, "After the sign the station reads one number and nothing else.", "bad_number")
    after = apply(store, FRONT[sign[0]], BEHIND[sign[1]], amount)
    return Reaction(True, after, describe_store(after))


def all_signs():
    return [a + b for a in SHAPES for b in SHAPES]
