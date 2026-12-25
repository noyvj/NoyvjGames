"""The save: only validated things load, answers are answered again, and a round trip changes nothing."""

import json

import game
from helpers import call, fresh, play


def state():
    return json.loads(json.dumps(game.get_state()))


def test_a_played_game_round_trips():
    fresh()
    play("ilse")
    play("dev")
    call("compare", event="the-rumour")
    call("card", id="farms-share")
    call("rewind", to=5)
    call("hint")
    saved = state()
    game.load_state(saved)
    assert state() == saved
    fresh()
    game.load_state(saved)
    assert state() == saved and saved["rewinds"] == 1 and saved["schema"] == 1


def test_rubbish_never_loads():
    fresh()
    for data in (None, [], 7, "x", {"paths": "no"}, {"paths": {"ilse": "000"}}, {"paths": {"nobody": [0]}}, {"seen": 4},
                 {"versions": {"ilse": 3}}, {"compared": ["the-rumour"]}, {"rungs": {"ilse-1a": 9}}, {"rewinds": -1},
                 {"rewinds": True}, {"last": ["ilse"]}, {"current": "mars"}, {"cards": [1, None, "made-up"]}):
        game.load_state(data)
        assert state() == {}, data


def test_an_answer_that_is_not_open_cuts_the_path_there():
    fresh()
    game.load_state({"paths": {"ilse": [0, 0, 1, 2, 0]}})
    assert game.game.paths["ilse"] == [0, 0, 1, 2, 0]
    game.load_state({"paths": {"ilse": [0, 0, 0, 2, 0]}})       # "admit the night watering" without having done it
    assert game.game.paths["ilse"] == [0, 0, 0]
    game.load_state({"paths": {"ilse": [0] * 40}})
    assert len(game.game.paths["ilse"]) == 14


def test_achievements_are_written_but_never_believed():
    fresh()
    game.load_state({"achievements_earned": ["every_ending"]})
    assert state() == {}


def test_loading_keeps_the_difficulty():
    fresh("hard")
    game.load_state({"rewinds": 2})
    assert call("open")["difficulty"] == "hard"
    fresh()
