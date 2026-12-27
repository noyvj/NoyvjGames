"""Saves: round trips, the committed fixtures, and hostile data."""

import json
from pathlib import Path

import game
import state as states
from helpers import deliver, enter, fresh, h
from shared_state import state_problems

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def roundtrip():
    saved = json.loads(json.dumps(game.get_state()))
    game.load_state(saved)
    assert game.get_state() == saved
    assert not state_problems(saved)
    return saved


def test_a_part_planned_round_survives_a_save():
    fresh()
    deliver("r1-1")
    deliver("night-4")
    h("start", round="r3-3")
    enter(states.CAMPAIGN["r3-3"]["ref"][:4])
    h("launch")
    h("hint")
    saved = roundtrip()
    assert set(saved["bench"]) == {"id", "stops", "hinted", "failed"} and saved["night"] == {"count": 1, "recent": [4]}
    h("start", round="night-12")
    assert roundtrip()["bench"]["id"] == "night-12"


def test_the_committed_fixtures_still_load_unchanged():
    files = sorted(FIXTURES.glob("*.json"))
    assert {p.name for p in files} >= {"fresh.json", "mid_game.json"}
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        game.load_state(data)
        assert game.get_state() == data, path.name
        assert "error" not in h("open")


def test_hostile_saves_keep_only_what_adds_up():
    for junk in (None, 4, "x", [], {"delivered": 3}, {"night": "no"}, {"bench": []}, {"bench": {"id": "r9-9"}}, {"bench": {"id": ["r1-1"]}},
                 {"bench": {"id": "night-x"}}, {"met": "harbour"}):
        game.load_state(junk)
        assert game.get_state() == {}, junk
    game.load_state({"delivered": {"r1-1": {"thrifty": "yes", "unaided": True}, "nope": {}, "r1-2": 7},
                     "night": {"count": -4, "recent": [0, 2, 2, "3", True, 5]}, "met": ["cinder", "atlantis", 4], "second": 1,
                     "achievements_earned": ["gold_album"]})
    state = game.get_state()
    assert state["delivered"] == {"r1-1": {"unaided": True}} and state["met"] == ["cinder"] and "second" not in state
    assert state["night"] == {"count": 2, "recent": [2, 5]}
    assert "gold_album" not in state["achievements_earned"]


def test_a_plan_that_does_not_add_up_is_trimmed():
    rnd = states.CAMPAIGN["r1-1"]
    ref = rnd["ref"]
    game.load_state({"bench": {"id": "r1-1", "stops": [[ref[0][0], [99, "0", 0, 0]], ref[1], ["nowhere", []], ref[2]], "hinted": "yes"}})
    bench = game.get_state()["bench"]
    assert len(bench["stops"]) == 2 and "hinted" not in bench and set(bench["stops"][0][1]) <= {0}
    game.load_state({"bench": {"id": "r1-1", "stops": [["nowhere", []]]}})
    assert game.get_state()["bench"]["stops"] == [[rnd["home"], []]]
    game.load_state({"bench": {"id": "r1-1", "stops": "x"}})
    assert game.get_state()["bench"]["stops"] == [[rnd["home"], []]]
