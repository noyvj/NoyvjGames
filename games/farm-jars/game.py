"""Pantry Shelves: the engine's single entry point. The page sends one JSON string to `handle` and draws the JSON that comes back;
`get_state()` / `load_state()` are the shared save widget's contract. Actions are listed in shared/workshop_core.py; the moves are
{"action": "move", "do": "place", "jar": 0, "s": 0, "d": 0, "c": 0} or {"do": "lift", "s": 0, "d": 0, "c": 0}."""

import farm_core
import rules
import workshop_core

workshop = farm_core.Plot(rules)
handle = workshop.handle
get_state = workshop.get_state


def load_state(data):
    workshop.load(data)
    workshop_core.refresh_page()
