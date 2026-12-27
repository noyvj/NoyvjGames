"""Tool Tidy: the engine's single entry point. Actions are listed in shared/workshop_core.py; the moves are
{"action": "move", "do": "place", "tool": 0, "turns": 0, "r": 0, "c": 0} and {"do": "lift", "tool": 0}."""

import rules
import workshop_core

workshop = workshop_core.Workshop(rules)
handle = workshop.handle
get_state = workshop.get_state


def load_state(data):
    workshop.load(data)
    workshop_core.refresh_page()
