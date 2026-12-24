"""Lexis -- drawing the Compound language's signs by code.

Every component is a small set of strokes in a 24 by 24 box, written as SVG path data, so the art is
generated from data (the project rule: no generated images) and a glyph is just its two components drawn
side by side. The shapes are deliberately abstract: no stroke resembles the thing it means, because
resemblance would hand the player the answer and the point of this rung is deduction.

`COMPONENT_PATHS` is what the view draws; the tests check every component has a path inside the box and that
no two components look alike.
"""

from bridge import MARKERS
from compound import COMPONENTS

BOX = 24

COMPONENT_PATHS = {
    "k": "M3 8 L9 4 L9 12 L15 8 L15 16 L21 12",          # a zigzag
    "m": "M12 3 L12 21 M4 12 L20 12 M7 6 L17 18",          # a cross with one diagonal
    "t": "M18 4 C6 4 6 20 18 20",                          # an open curve
    "o": "M6 5 L6 11 M12 5 L12 11 M18 5 L18 11",           # three short ticks
    "u": "M4 18 L20 18 M12 4 L12 14 M9 21 L15 21",         # a long base with a stem
}

# Rung 3's three marker letters: small signs that follow a noun. Like the components they are abstract (a
# triangle, a wave, a diamond) and none suggests "more", "none" or "how many".
MARKER_PATHS = {
    "p": "M4 20 L12 4 L20 20 Z",                              # a triangle
    "n": "M3 12 C3 5 10 5 12 12 C14 19 21 19 21 12",          # a wave
    "q": "M12 3 L21 12 L12 21 L3 12 Z",                       # a diamond
}


# Rung 4's five number signs and rung 5's three shapes. Abstract like the rest: none looks like an amount.
TALLY_PATHS = {
    "a": "M17 5 C6 3 6 12 12 12 C18 12 18 21 7 19",             # an S curve
    "b": "M6 6 L18 6 L6 18 L18 18",                              # a Z
    "c": "M4 8 L20 8 M4 16 L20 16 M12 8 L12 16",                 # a beam
    "d": "M12 4 C23 4 23 20 12 20 C1 20 1 4 12 4 M12 9 L12 15",  # a ring with a tick
    "e": "M5 5 L19 19 M19 5 L13 11",                             # a broken cross
}

TURNING_PATHS = {
    "r": "M5 21 L5 7 C5 2 19 2 19 7 L19 21",                     # an arch
    "s": "M3 13 L9 19 L21 4",                                    # a slanted hook
    "v": "M12 3 L12 13 M5 21 C5 11 19 11 19 21",                 # a stem over a cup
}


def glyph_paths(glyph):
    """The component paths of a glyph, in reading order, each with its box offset (0 for the first part)."""
    return [{"code": code, "d": COMPONENT_PATHS[code]} for code in glyph if code in COMPONENT_PATHS]


def covered_components():
    return set(COMPONENT_PATHS) == set(COMPONENTS)


def covered_markers():
    return set(MARKER_PATHS) == set(MARKERS)


def all_paths():
    """Everything the view can draw, keyed by its letter (components and markers never share a letter)."""
    return {**COMPONENT_PATHS, **MARKER_PATHS}
