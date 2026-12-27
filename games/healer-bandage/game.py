"""Neat Wrap: the engine's single entry point. The page sends one JSON string to `handle` and draws the JSON that comes back;
`get_state()` / `load_state()` are the shared save widget's contract. Actions are listed in shared/workshop_core.py; the moves are
{"action": "move", "do": "tap", "cell": 3} (wraps the next square, or unwinds back to a wrapped one)."""

import healer_core
import rules
import workshop_core

workshop = healer_core.Healer(rules)
handle = workshop.handle
get_state = workshop.get_state


def load_state(data):
    workshop.load(data)
    workshop_core.refresh_page()
