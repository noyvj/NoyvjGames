"""Playing the engine from a test: every helper goes through handle(), the way the page does."""

import json

import game
import state as states


def h(action, **more):
    return json.loads(game.handle(json.dumps(dict(more, action=action))))


def fresh(level="normal"):
    h("difficulty", level=level)
    return h("reset")


def enter(stops):
    """Type a plan into the desk (the round must be on it already)."""
    for index, (station, loads) in enumerate(stops):
        if index:
            assert h("go", station=station)["ok"], (index, station)
        for pid in loads:
            assert h("load", stop=index, parcel=pid)["ok"], (index, pid)


def deliver(rid):
    """Deliver one round with its stored plan."""
    assert h("start", round=rid)["ok"]
    enter(states.round_for(rid)["ref"])
    view = h("launch")
    assert view["delivered"], (rid, view["message"])
    return view
