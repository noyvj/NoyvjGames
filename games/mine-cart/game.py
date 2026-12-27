"""Cart Line: the engine's single entry point. The page sends one JSON string to `handle` and draws the JSON that comes back;
`get_state()` / `load_state()` are the shared save widget's contract. Actions are listed in shared/workshop_core.py; the moves are
{"action": "move", "do": "lay", "kind": "straight", "curve" or "switch", "r": 0, "c": 0} or {"do": "lift", "r": 0, "c": 0}."""

import mine_core
import rules
import workshop_core

workshop = mine_core.Shaft(rules)
handle = workshop.handle
get_state = workshop.get_state


def load_state(data):
    workshop.load(data)
    workshop_core.refresh_page()
