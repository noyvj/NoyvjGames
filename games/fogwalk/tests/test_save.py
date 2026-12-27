"""Saves: round trips, the committed fixtures, and hostile data."""

import json
from pathlib import Path

import game
import terrain
import world
from helpers import finish, fresh, h
from shared_state import state_problems

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def roundtrip():
    saved = json.loads(json.dumps(game.get_state()))
    game.load_state(saved)
    assert game.get_state() == saved
    assert not state_problems(saved)
    return saved


def mid_game():
    fresh()
    finish("v1")
    h("start", valley="n-9")
    for _ in range(5):
        h("hint")
    h("start", valley="v11")
    for _ in range(9):
        h("hint")
    h("pin", cell=game.game.run["lamps"][0])


def test_a_part_walked_valley_survives_a_save():
    fresh()
    assert game.get_state() == {}
    mid_game()
    saved = roundtrip()
    assert saved["current"] == "v11" and saved["walk"]["code"] == 9 and set(saved["runs"]) == {"v1", "v11"}
    assert all(isinstance(v, str) for v in saved["mapped"].values()), "81 squares do not fit in a JavaScript number"
    assert h("open")["valley"]["id"] == "v11"


def test_the_committed_fixtures_still_load_unchanged():
    files = sorted(FIXTURES.glob("*.json"))
    assert {p.name for p in files} >= {"fresh.json", "mid_game.json"}
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        game.load_state(data)
        assert game.get_state() == data, path.name
        assert "error" not in h("open")


def test_hostile_saves_keep_only_what_adds_up():
    for junk in (None, 4, "x", [], {"runs": 3}, {"mapped": []}, {"mapped": {"v1": 5}}, {"mapped": {"v1": "zz"}}, {"walk": {"code": 0}},
                 {"walk": {"code": "2"}}, {"runs": {"v77": {}}}, {"current": "v1"}, {"catalogue": "all"}, {"stars": {"v1": {"light": True}}}):
        game.load_state(junk)
        assert game.get_state() == {}, junk
    gate = world.CAMPAIGN["v1"]["gate"]
    game.load_state({"runs": {"v1": {"lamps": [gate, -1, 999, "3", True, gate - 7, gate - 7], "pins": [gate - 7, 2], "moves": -5,
                                     "found": ["kettle_well", "nope"], "hinted": "yes"}},
                     "catalogue": ["kraken", 4], "walks": {"count": -4, "recent": [0, 2, 2, "3", True, 5]}, "achievements_earned": ["full_catalogue"]})
    state = game.get_state()
    assert state["runs"]["v1"] == {"lamps": [gate - 7], "pins": [gate - 7]}
    assert state["walks"] == {"count": 2, "recent": [2, 5]} and "catalogue" not in state
    assert "full_catalogue" not in state.get("achievements_earned", [])


def test_more_lanterns_than_there_are_get_left_behind():
    free = list(terrain.bits(terrain.standable(world.CAMPAIGN["v1"])))
    game.load_state({"runs": {"v1": {"lamps": free}}})
    assert len(game.get_state()["runs"]["v1"]["lamps"]) == 4
