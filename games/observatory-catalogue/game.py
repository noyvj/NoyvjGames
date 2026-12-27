"""Night Plates: the engine's single entry point. The page sends one JSON string to `handle` and draws the JSON that comes back;
`get_state()` / `load_state()` are the shared save widget's contract. Actions are listed in shared/workshop_core.py; the moves are
{"action": "move", "do": "slide", "night": 1, "way": "left"} or {"do": "tag", "night": 0, "r": 2, "c": 3, "as": "A"}."""

import observatory_core
import rules
import workshop_core

workshop = observatory_core.Observatory(rules)
handle = workshop.handle
get_state = workshop.get_state


def load_state(data):
    workshop.load(data)
    workshop_core.refresh_page()
