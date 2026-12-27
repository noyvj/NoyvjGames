"""Gear Train: the engine's single entry point. The page sends one JSON string to `handle` and draws the JSON that comes back;
`get_state()` / `load_state()` are the shared save widget's contract. Actions are listed in shared/workshop_core.py; the moves are
{"action": "move", "do": "add", "wheel": 0}, {"do": "flip", "at": 0} or {"do": "remove", "at": 0}."""

import bench_core
import rules
import workshop_core

workshop = bench_core.Bench(rules)
handle = workshop.handle
get_state = workshop.get_state


def load_state(data):
    workshop.load(data)
    workshop_core.refresh_page()
