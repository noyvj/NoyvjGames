"""Dish Track: the engine's single entry point. The page sends one JSON string to `handle` and draws the JSON that comes back;
`get_state()` / `load_state()` are the shared save widget's contract. Actions are listed in shared/workshop_core.py; the moves are
{"action": "move", "do": "turn", "way": "L"} (L R U D H) or {"do": "cut", "beat": 3} (keep only the first 3 beats)."""

import observatory_core
import rules
import workshop_core

workshop = observatory_core.Observatory(rules)
handle = workshop.handle
get_state = workshop.get_state


def load_state(data):
    workshop.load(data)
    workshop_core.refresh_page()
