"""Dream Threads: the engine's single entry point. The page sends one JSON string to `handle` and draws the JSON that comes back;
`get_state()` / `load_state()` are the shared save widget's contract. Actions are listed in shared/workshop_core.py; the moves are
{"action": "move", "do": "join", "a": 0, "b": 3, "side": 0}, {"do": "flip", "at": 0} or {"do": "cut", "at": 0}."""

import healer_core
import rules
import workshop_core

workshop = healer_core.Healer(rules)
handle = workshop.handle
get_state = workshop.get_state


def load_state(data):
    workshop.load(data)
    workshop_core.refresh_page()
