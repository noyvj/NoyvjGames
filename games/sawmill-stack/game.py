"""Log Stack: the engine's single entry point. The page sends one JSON string to `handle` and draws the JSON that comes back;
`get_state()` / `load_state()` are the shared save widget's contract. Actions are listed in shared/workshop_core.py; the moves are
{"action": "move", "do": "drop", "log": 0, "col": 0, "flip": 0} or {"do": "lift", "log": 0}."""

import rules
import sawmill_core
import workshop_core

workshop = sawmill_core.Mill(rules)
handle = workshop.handle
get_state = workshop.get_state


def load_state(data):
    workshop.load(data)
    workshop_core.refresh_page()
