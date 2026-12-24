"""Lexis -- the saved extras that sit beside the five planets (crew talks and the side rooms).

Each extra owns one value under `state.rooms[<name>]`, saved only once it holds something. Its module gives
`clean(raw)` (a value or None, never raising) and `merge(mine, theirs)` (never losing what is already here).
Nothing here ever changes a planet, a scene or a puzzle.
"""

import talks

STORES = {"talks": talks}


def saved(state):
    """The part of the save that belongs to the extras (empty until something was done)."""
    return {name: value for name, value in state.rooms.items() if value}


def load(state, raw):
    """Merge a saved `rooms` object into the state, one extra at a time."""
    if not isinstance(raw, dict):
        return
    for name, module in STORES.items():
        theirs = module.clean(raw.get(name))
        if theirs:
            mine = state.rooms.get(name)
            state.rooms[name] = module.merge(mine, theirs) if mine else theirs
