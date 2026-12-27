"""Rising Air: the engine's single entry point. The page sends one JSON string to `handle` and draws the JSON that comes back;
`get_state()` / `load_state()` are the shared save widget's contract. Actions are listed in shared/workshop_core.py; the moves are
{"action": "move", "do": "drill", "r": 0, "c": 2}, {"action": "move", "do": "turn"}, {"action": "move", "do": "cast"}."""

import rules
import smithy_core
import workshop_core

workshop = smithy_core.Smithy(rules)
handle = workshop.handle
get_state = workshop.get_state


def load_state(data):
    workshop.load(data)
    workshop_core.refresh_page()
