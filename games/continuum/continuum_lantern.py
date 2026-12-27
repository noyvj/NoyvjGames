"""The lantern keeper's page side (R4-PO-1): where you stand, what you carry, and the actions lantern.js calls.

Python holds the walk; lantern.js only draws it. Your place and load are for this visit (never saved). Opening the walk
pauses the season clock and closing it gives the old speed back, so no season passes while you are out.

A lazy pack (LZ-4, modules.json): imported by game.load_optional() the first time the walk is opened. A save keeps
the deliveries in campaign.ui["lantern"], which loads and saves unchanged without this module."""

import json

import lantern

import continuum_runstate as runstate
from continuum_base import _resting
from continuum_renderer import render

_walk = {"x": 0, "y": 0, "facing": 1, "carry": None, "open": False, "speed": 0, "message": ""}


def _why_not():
    if runstate.campaign.revisiting is not None:
        return "You cannot make deliveries in a Look Back."
    if runstate.sprint_era is not None:
        return "Deliveries rest during an era sprint."
    if _resting():
        return "Deliveries rest during a challenge run or a consulting case."
    return ""


def _people():
    done = lantern.record(runstate.campaign.ui, runstate.state.season)["done"]
    out = []
    for number, person in enumerate(lantern.residents(runstate.state.season, runstate.state.era)):
        steps = len(lantern.path((_walk["x"], _walk["y"]), (person["x"], person["y"])))
        out.append({**person, "number": number, "done": number in done, "steps": steps,
                    "asks": lantern.ASKS[person["need"]]})
    return out


def _where():
    here = (_walk["x"], _walk["y"])
    facing = _walk["facing"]
    text = "You are at the storehouse." if here == lantern.STORE else "You are out in the streets."
    steps = lantern.ahead(*here, facing)
    ahead = f"{steps} step{'s' if steps != 1 else ''} of open street" if steps else "a wall"
    text += f" Facing {lantern.FACING[facing]}: {ahead}."
    person = next((p for p in _people() if (p["x"], p["y"]) == here and not p["done"]), None)
    if person:
        text += f" {person['name']} is right here and {person['asks']}."
    return text


def lantern_state_json():
    state = runstate.state
    return json.dumps({
        "walls": lantern.walls(), "size": lantern.SIZE, "store": list(lantern.STORE),
        "player": {"x": _walk["x"], "y": _walk["y"], "facing": _walk["facing"]},
        "carry": _walk["carry"], "people": _people(), "where": _where(), "message": _walk["message"],
        "blocked": _why_not(), "visits": lantern.record(runstate.campaign.ui, state.season)["visits"],
        "era": state.era,
        "supplies": [
            {"id": key, "label": label, "cost": ", ".join(f"{amount:g} {name}" for name, amount in cost.items()),
             "can": lantern.can_afford(state, key)}
            for key, (label, cost, _lift, _words) in lantern.SUPPLIES.items()
        ],
    })


def _step(sign):
    dx, dy = lantern.STEPS[_walk["facing"]]
    x, y = _walk["x"] + sign * dx, _walk["y"] + sign * dy
    if lantern.is_wall(x, y):
        _walk["message"] = "A wall is in the way."
    else:
        _walk["x"], _walk["y"] = x, y


def _walk_to(goal):
    route = lantern.path((_walk["x"], _walk["y"]), goal)
    if route:
        last = route[-2] if len(route) > 1 else (_walk["x"], _walk["y"])
        _walk["facing"] = lantern.STEPS.index((goal[0] - last[0], goal[1] - last[1]))
        _walk["x"], _walk["y"] = goal


def _give():
    here = (_walk["x"], _walk["y"])
    person = next((p for p in _people() if (p["x"], p["y"]) == here and not p["done"]), None)
    if person is None:
        _walk["message"] = "Nobody here is waiting for anything."
    elif _walk["carry"] != person["need"]:
        _walk["message"] = f"{person['name']} {person['asks']}. The storehouse has it."
    else:
        line = lantern.deliver(runstate.campaign.ui, runstate.state, person["number"], _walk["carry"])
        if line is None:
            _walk["message"] = "The stores cannot spare it just now."
            return
        _walk["carry"] = None
        _walk["message"] = line
        render()


def lantern_do(action, arg=""):
    """One action from lantern.js. Returns the new state as JSON."""
    _walk["message"] = ""
    if action == "open":
        if not _walk["open"]:
            _walk.update(open=True, speed=runstate.sim_speed)
            runstate.sim_speed = 0
            render()
    elif action == "close":
        if _walk["open"]:
            _walk["open"] = False
            runstate.sim_speed = _walk["speed"]
            render()
    elif _why_not():
        _walk["message"] = _why_not()
    elif action == "forward":
        _step(1)
    elif action == "back":
        _step(-1)
    elif action in ("left", "right"):
        _walk["facing"] = (_walk["facing"] + (1 if action == "right" else -1)) % 4
    elif action == "walk":
        if arg == "store":
            _walk_to(lantern.STORE)
        else:
            person = next((p for p in _people() if str(p["number"]) == str(arg)), None)
            if person:
                _walk_to((person["x"], person["y"]))
    elif action == "take":
        if (_walk["x"], _walk["y"]) != lantern.STORE:
            _walk["message"] = "Supplies are handed out at the storehouse."
        elif arg in lantern.SUPPLIES:
            _walk["carry"] = arg
            _walk["message"] = f"You are carrying {lantern.SUPPLIES[arg][0].lower()}."
    elif action == "give":
        _give()
    return lantern_state_json()
