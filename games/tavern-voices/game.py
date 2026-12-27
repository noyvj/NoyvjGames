"""Overheard at the Stove: the engine's single entry point. The page sends one JSON string to `handle` and draws the JSON that comes back;
`get_state()` / `load_state()` are the shared save widget's contract. Actions are listed in shared/workshop_core.py; the moves are
{"action": "move", "do": "put", "speaker": 0, "remark": 1} (swaps if the regular is named elsewhere) or {"do": "lift", "remark": 1}."""

import rules
import tavern_core
import workshop_core

workshop = tavern_core.Tavern(rules)
handle = workshop.handle
get_state = workshop.get_state


def load_state(data):
    workshop.load(data)
    workshop_core.refresh_page()
