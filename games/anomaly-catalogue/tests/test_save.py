"""The save contract: a fresh survey saves as {}, a survey comes back exactly, and a damaged save can never crash."""

import json

import game
import rooms
from helpers import file_room, fresh, h


def saved():
    return json.loads(json.dumps(game.get_state()))


def test_a_fresh_game_saves_as_nothing():
    fresh()
    assert game.get_state() == {}


def test_a_survey_comes_back_exactly():
    fresh()
    for rid in ("r01", "r02", "r03"):
        file_room(rid)
    file_room("r05", 2)
    h("hint")
    h("lens", x=10, y=10)
    h("compare")
    data = saved()
    assert data["schema"] == 1 and data["current"] == "r05" and data["hinted"] == ["r05"] and data["rungs"] == {"r05": 1}
    assert "first_entry" in data["achievements_earned"]
    fresh()
    game.load_state(data)
    assert saved() == data and h("open")["room"]["id"] == "r05"


def test_the_achievements_list_is_written_but_never_read_back():
    fresh()
    game.load_state({"achievements_earned": ["full_catalogue"]})
    assert game.get_state() == {} and h("open")["achievements_summary"]["earned"] == 0


def test_damaged_saves_load_as_far_as_they_can():
    for bad in (None, 5, "x", [], {"filed": 3}, {"filed": {"r01": "clock"}}, {"filed": {"zz": ["clock"]}}, {"taps": True}, {"taps": -4},
                {"hinted": "r01"}, {"rungs": {"r01": 9}}, {"current": "r24"}, {"current": 4}, {"filed": {"r01": [1, None, "nope"]}}):
        game.load_state(bad)
        assert game.get_state() == {}, bad
        assert h("open")["room"]["id"] == "r01"
    game.load_state({"filed": {"r01": ["clock", "clock", "plant", "ghost"]}, "taps": 3})
    assert saved()["filed"] == {"r01": ["clock", "plant"]}
    assert rooms.anomalies("r01")
    fresh()
