"""Lexis -- the hail (R4-PX-7): the one message every world opens with, each in its own writing.

It is the same three words everywhere (hello, we are here, answer when you can). Only the way of writing it
changes, getting longer and denser planet by planet as a show of difficulty. None of the signs used here is
a puzzle sign: planet 1 uses the three word groups the language leaves unused, and the others use strokes of
their own, so the hail never gives an answer away.
"""

LEVELS = {"pulse": "Starter", "compound": "Medium", "bridge": "Hard", "tally": "Hard", "turning": "Hard"}

PULSE_HAIL = ("1100", "1101", "1110")          # unused word forms (pulse.py)

STROKES = (
    "M4 12 A8 8 0 0 1 20 12",
    "M5 5 L12 19 L19 5",
    "M4 7 L20 7 M4 17 L20 17",
    "M12 4 L12 14 M12 19 L12 20",
    "M6 18 C10 2 14 2 18 18",
    "M5 12 L9 12 M15 12 L19 12 M12 5 L12 19",
)

PARTS = {"compound": 2, "bridge": 3, "tally": 4, "turning": 5}


def view(planet):
    """{planet, level, marks} for planet 1, {planet, level, words: [[svg path]]} for the others."""
    out = {"planet": planet, "level": LEVELS[planet]}
    if planet == "pulse":
        out["marks"] = list(PULSE_HAIL)
        return out
    size, shift = PARTS[planet], list(PARTS).index(planet)
    out["words"] = [[STROKES[(word * 2 + part * (word + 1) + shift) % len(STROKES)] for part in range(size)]
                    for word in range(len(PULSE_HAIL))]
    return out
