"""Vein Survey: the engine's single entry point. The page sends one JSON string to `handle` and draws the JSON that comes back;
`get_state()` / `load_state()` are the shared save widget's contract. Actions are listed in shared/workshop_core.py; the moves are
{"action": "move", "do": "set", "r": 0, "c": 0, "to": 1 (ore) or 2 (rock)} or {"do": "line", "axis": "r" or "c", "i": 0}."""

import mine_core
import rules
import workshop_core

workshop = mine_core.Shaft(rules)
handle = workshop.handle
get_state = workshop.get_state


def load_state(data):
    workshop.load(data)
    workshop_core.refresh_page()
