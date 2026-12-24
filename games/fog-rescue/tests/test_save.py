"""The save contract: what is written comes back, and nothing in a save is trusted."""

import json

import game
import woods
from helpers import clear, fresh, h


def round_trip():
    state = json.loads(json.dumps(game.get_state()))
    game.load_state(state)
    assert json.loads(json.dumps(game.get_state())) == state
    return state


def test_progress_round_trips():
    fresh()
    clear("c1w1")
    h("wood", id="c1w3")
    view = h("open")
    h("light", n=next(lamp["n"] for lamp in view["wood"]["lanterns"] if lamp["reach"]))
    h("hint")
    h("back")
    state = round_trip()
    assert state["schema"] == 1 and state["current"] == "c1w3" and state["tags"] == ["c1w1"]
    assert state["tally"]["backs"] == 1 and state["rungs"] == {"c1w3": 1}
    assert state["achievements_earned"] == ["first_light"]


def test_loading_keeps_the_difficulty_of_this_browser():
    fresh("easy")
    clear("c1w1")
    state = game.get_state()
    h("difficulty", level="hard")
    game.load_state(state)
    assert game.game.difficulty == "hard" and "difficulty" not in state


def test_nothing_in_a_save_is_trusted():
    fresh()
    bad = {"current": "c5w8", "best": {"c1w1": [0], "c1w2": [99], "c1w3": "123", "zz": [1], "c1w4": [1, 1]},
           "seq": {"c1w1": [True], "c1w2": [-1], "c1w3": []}, "tags": ["c1w1", 7, "c2w1"], "rungs": {"c1w1": 9, "zz": 1},
           "tally": {"lit": -5, "backs": "3", "restores": 2}, "waited": "yes", "achievements_earned": ["all_forty"]}
    game.load_state(bad)
    state = game.get_state()
    assert state == {"tally": {"lit": 0, "backs": 0, "restores": 2}, "schema": 1}
    view = h("open")
    assert view["wood"]["id"] == "c1w1" and view["totals"]["cleared"] == 0
    for junk in (None, [], "x", 3, {"best": [], "seq": 5, "tags": {}, "tally": []}):
        game.load_state(junk)
        assert game.get_state() == {}


def test_a_mark_needs_a_walk_short_enough_for_the_easy_bar():
    fresh()
    clear("c1w1")
    state = game.get_state()
    wd = game.wood_of("c1w1")
    par = woods.BY_ID["c1w1"]["par"]
    assert len(state["best"]["c1w1"]) == par and wd.home(wd.play(state["best"]["c1w1"]))
    game.load_state({"tags": ["c1w2"], "best": state["best"]})
    assert game.get_state().get("tags") is None
