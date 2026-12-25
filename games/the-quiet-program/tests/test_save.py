"""The save: a fresh game is {}, a played one comes back the same, and nothing in a bad save is trusted."""

import json

import game
from helpers import beats, deliver, fresh, h, play


def saved():
    return json.loads(json.dumps(game.get_state()))


def test_a_fresh_game_saves_as_nothing():
    fresh()
    assert saved() == {}


def test_a_played_game_comes_back_the_same():
    fresh()
    deliver("c1e1")
    deliver("c4e1")
    play("c2e2", beats("c2e2")[:2])
    h("say", token=beats("c2e2")[2][0])
    h("hint")
    h("hour", n=2)
    deliver("c5e6")
    h("ending", id="archived")
    h("evening", id="c2e2")
    state = saved()
    assert state["remembered"] and state["endings"] == ["archived"] and state["schema"] == 1 and state["achievements_earned"]
    fresh("hard")
    game.load_state(state)
    assert saved() == state and game.game.difficulty == "hard", "the difficulty choice is the page's, not the save's"


def test_nothing_in_a_bad_save_is_trusted():
    fresh()
    for junk in (None, [], "x", 5, {"won": 3, "plans": [], "hours": "all", "tally": 1}):
        game.load_state(junk)
        assert saved() == {}
    game.load_state({
        "current": "nowhere",
        "won": {"c1e1": [["s:A:hm>yw"]], "c1e2": [["s:A:yw>sd"]], "c1e3": [[], [], [], []], "zz": [[]], "c1e4": "yes"},
        "plans": {"c1e1": {"b": [["s:A:sd>yw"]], "p": []}, "c1e2": {"b": [], "p": ["s:A:yw>sd", "s:A:sd>pl", 7]}, "c1e3": 4},
        "short": ["c1e1", 9], "rungs": {"c1e1": 9, "c1e2": True}, "hours": [0, 9, "1", True], "endings": ["archived"],
        "remembered": True, "tally": {"beats": -4, "backs": "many"}, "achievements_earned": ["whole_net"]})
    assert saved() == {"plans": {"c1e2": {"b": [], "p": ["s:A:yw>sd"]}}, "schema": 1}


def test_a_save_in_the_middle_of_an_evening_keeps_the_beats_and_the_waiting_lines():
    fresh()
    play("c1e2", beats("c1e2")[:1])
    h("say", token=beats("c1e2")[1][0])
    state = saved()
    fresh()
    game.load_state(state)
    out = h("evening", id="c1e2")["evening"]
    assert out["beat"] == 2 and len(out["pending"]) == 1
