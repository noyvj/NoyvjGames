"""Small helpers for driving the engine the way the page does."""

import json

import cases
import game


def call(request):
    out = json.loads(game.handle(json.dumps(request)))
    assert "error" not in out, out
    return out


def start():
    call({"action": "difficulty", "level": "normal"})
    return call({"action": "reset"})


def picks(case_id):
    return [{"cause": e["by"], "k": e["k"]} for e in cases.BY_ID[case_id]["events"]]


def solve(case_id, cameras=True):
    """Go to a case, look through its cameras and give the true answer."""
    call({"action": "case", "id": case_id})
    if cameras:
        for n in cases.BY_ID[case_id]["key"]:
            call({"action": "watch", "n": n})
    return call({"action": "answer", "picks": picks(case_id)})


def round_trip():
    """Save, load into a fresh game and check nothing changed."""
    state = json.loads(json.dumps(game.get_state()))
    game.load_state(state)
    assert json.loads(json.dumps(game.get_state())) == state
    return state
