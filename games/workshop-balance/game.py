"""Blueprint Balance: the engine's single entry point. Actions are listed in shared/workshop_core.py; the moves are
{"action": "move", "do": "lay", "a": 0, "b": 2}, {"do": "lift", "a": 0, "b": 2} and {"do": "prop", "x": 3} (columns)."""

import rules
import workshop_core

workshop = workshop_core.Workshop(rules)
handle = workshop.handle
get_state = workshop.get_state


def load_state(data):
    workshop.load(data)
    workshop_core.refresh_page()
