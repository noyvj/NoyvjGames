"""What is inside a kept save slot, for the Desktop character menu: who has lived how many days and how steady their rhythm is.
It only reads the slot's state; nothing is loaded or changed."""

import art
import modes
import people
import personal
import runs
from world import S

SLOTS = 3


def summary(state):
    """{mode, days, cast: [{name, portrait, days, rhythm}]} for one saved state, or None if it is not a save."""
    if not isinstance(state, dict):
        return None
    mode = state.get("mode") if state.get("mode") in runs.MODES else "days"
    current = state.get("char") if state.get("char") in people.CAST else "you"
    found = runs.load_runs(state.get("runs")) or {}
    touches = personal._load(state.get("touches")) or {}
    cast = []
    for char in people.ORDER:
        run = found.get(runs.key_for(mode, char))
        if mode in ("shift", "jetlag") and char != "you":
            continue
        days = run["body"]["day"] if run else 0
        if not days and char != current:
            continue
        person = people.CAST[char]
        name, look = person["name"], person["look"]
        if char == "you":
            name, look = touches.get("name", name), dict(look, **touches.get("look", {}))
        cast.append({"name": name, "portrait": art.portrait(look, name), "days": days,
                     "rhythm": run["body"]["rhythm"] if run else 40})
    return {"mode": modes.NAMES[mode], "cast": cast,
            "days": sum(run["body"]["day"] for run in found.values())}


def read(req):
    states = req.get("states")
    S["slot_cards"] = [summary(s) for s in states[:SLOTS]] if isinstance(states, list) else []
    return ""


def view_part(view, char, run):
    view["slot_cards"] = S.pop("slot_cards", None)


ACTIONS = {"slot_cards": read}
