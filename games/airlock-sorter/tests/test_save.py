"""The save contract: get_state() is small plain JSON, load_state() takes any junk without breaking and gives the same game back."""

import json

import game
from helpers import fresh, h, play, send


def test_a_fresh_game_saves_as_nothing():
    fresh()
    assert game.get_state() == {}
    fresh("normal")
    h("open")
    assert game.get_state() == {}


def test_a_shift_half_way_survives_a_save_and_a_load():
    fresh()
    play("e1")
    h("start", shift="m2")
    send(True)
    send(False)
    send(True)
    saved = json.loads(json.dumps(game.get_state()))
    assert saved["run"]["index"] == 3 and saved["run"]["right"] == 2 and len(saved["run"]["misses"]) == 1
    before = game.game.parcel
    fresh()
    game.load_state(saved)
    assert game.get_state() == saved and game.game.parcel == before
    view = h("open")
    assert view["dock"]["active"] and view["dock"]["number"] == 4 and view["stats"]["sorted"] == 14


def test_a_loaded_shift_waits_for_the_player_when_there_is_a_clock():
    fresh("normal")
    h("start", shift="e3")
    saved = json.loads(json.dumps(game.get_state()))
    game.load_state(saved)
    assert h("open")["dock"]["waiting"] == "ready"
    h("speed", level="practice")
    game.load_state(saved)
    assert h("open")["dock"]["waiting"] == ""


def test_junk_saves_fall_back_field_by_field():
    fresh()
    for junk in (None, [], "x", 7, {"patches": "e1"}, {"run": {"shift": []}}, {"run": {"shift": "e1", "attempt": "a"}},
                 {"run": {"shift": "e1", "attempt": 1, "index": 99}}, {"tally": {"sorted": "many"}}, {"attempts": {"e1": -1, "zz": 2}},
                 {"run": {"shift": "e1", "attempt": 1, "index": 2, "misses": [["a"], [5, "lab"], [0, "moon"]], "right": 40}}):
        game.load_state(junk)
        assert h("open")["ok"]
    assert game.game.run["right"] == 2 and game.game.run["misses"] == []
    game.load_state({"patches": {"e1": {"star": 1}, "nope": {}, "m1": 3}, "best_streak": 2, "streak": 9})
    saved = game.get_state()
    assert saved["patches"] == {"e1": {}} and saved["best_streak"] == 9


def test_the_speed_is_never_saved_and_reset_keeps_it():
    fresh("faster")
    h("start", shift="e1")
    assert "faster" not in json.dumps(game.get_state())
    h("reset")
    assert game.speed == "faster" and game.get_state() == {}
