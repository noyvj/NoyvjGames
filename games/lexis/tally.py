"""Lexis -- rung 4: the Tally language (planet 4).

Numbers are written with five signs, one per digit, and they are NOT written the way planet 1 wrote them:
there are five steps to a place instead of two, and the smallest place comes FIRST. A message is one or two
number signs; the station lights that many tiles on its wall (it shows the number, it does not add).

The sign codes are opaque letters (nothing in "c" suggests four); the view draws each as its own strokes.
Values: a two, b nothing, c four, d one, e three.
"""

from dataclasses import dataclass

DIGITS = {"a": 2, "b": 0, "c": 4, "d": 1, "e": 3}
BASE = 5
MAX_PLACES = 2
WALL_TILES = BASE ** MAX_PLACES           # 25 tiles: every two-sign number fits


def number_of(token):
    """The number a token spells under the TRUE rule, or None when it is not one or two number signs."""
    if not 0 < len(token) <= MAX_PLACES or any(c not in DIGITS for c in token):
        return None
    return sum(DIGITS[c] * BASE ** place for place, c in enumerate(token))


def spell(n):
    """The shortest way to write `n` (0..24)."""
    if not 0 <= n < WALL_TILES:
        raise ValueError(f"{n} cannot be written in two signs")
    code = {value: letter for letter, value in DIGITS.items()}
    return code[n % BASE] + (code[n // BASE] if n >= BASE else "")


def describe_wall(lit):
    if not lit:
        return "The wall is dark."
    return "On the wall, 1 tile is lit." if lit == 1 else f"On the wall, {lit} tiles are lit."


@dataclass(frozen=True)
class Reaction:
    understood: bool
    wall: int
    text: str
    reason: str = ""


def react(token, wall):
    if not token:
        return Reaction(False, wall, "Nothing was sent. The wall stays as it is.", "silence")
    if any(c not in DIGITS for c in token):
        return Reaction(False, wall, "The station shows numbers here. Part of that is not a number sign.", "not_a_number")
    if len(token) > MAX_PLACES:
        return Reaction(False, wall, "That is longer than anything the wall can show. It stays as it is.", "too_long")
    lit = number_of(token)
    return Reaction(True, lit, describe_wall(lit))
