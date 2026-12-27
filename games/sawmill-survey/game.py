"""Forest Survey: the engine's single entry point. The page sends one JSON string to `handle` and draws the JSON that comes back;
`get_state()` / `load_state()` are the shared save widget's contract. Actions are listed in shared/workshop_core.py; the moves are
{"action": "move", "do": "walk", "r": 0, "c": 0} or {"do": "mark", "r": 0, "c": 0}."""

import rules
import sawmill_core
import workshop_core

workshop = sawmill_core.Mill(rules)
handle = workshop.handle
get_state = workshop.get_state


def load_state(data):
    workshop.load(data)
    workshop_core.refresh_page()
