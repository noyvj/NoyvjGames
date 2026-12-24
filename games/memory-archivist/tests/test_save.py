"""The save contract: round trips, a fresh game is {}, and a damaged save never breaks anything."""

import json

import game
from helpers import fresh, go, h, restore, solution


def roundtrip():
    state = json.loads(json.dumps(game.get_state()))
    game.load_state(state)
    assert json.loads(json.dumps(game.get_state())) == state
    return state


def test_a_played_game_round_trips():
    fresh()
    for i in range(5):
        restore("k%d" % (i + 1))
    go("c1")
    h("add", scrap=2)
    h("hint")
    h("check")
    h("clean", scrap=sorted(game.memory_of("c1").corrupted)[0])
    h("read", id="k1")
    state = roundtrip()
    assert state["current"] == "c1" and state["restored"] == ["k1", "k2", "k3", "k4", "k5"] and "slots" in state
    assert state["slots"]["c1"].count(None) == 5 and state["checked"] == ["c1"] and state["rungs"] == {"c1": 1}
    out = h("open")
    assert out["memory"]["id"] == "c1" and out["memory"]["slots"][0]["key"] == 2


def test_a_restored_memory_stays_laid_out_and_a_scattered_one_stays_scattered():
    fresh()
    restore("k1")
    state = roundtrip()
    assert "slots" not in state
    assert h("open")["memory"]["restored"]
    h("scatter")
    state = roundtrip()
    assert state["slots"] == {"k1": [None] * 5}
    out = h("open")
    assert not out["memory"]["restored"] and out["memory"]["archived"] and out["totals"]["restored"] == 1


def test_damaged_saves_are_dropped_field_by_field():
    fresh()
    sol = solution("k2")
    game.load_state({"current": "w8", "restored": ["k1", "zz", 4], "clean": ["k1", "k3"], "read": "k1", "slots": {
        "k2": list(sol), "k3": [0, 0, None, None, None], "k4": [1, None], "k5": [9, None, None, None, None], "zz": [0], "k6": [True, None, None, None, None]},
        "rungs": {"k2": 9, "k3": 2}, "cleaned": ["c1:99", "c1:x", "nope:1", "k1:0"], "tally": {"placed": -3, "checks": "4"}, "story": True,
        "achievements_earned": ["all_forty"]})
    g = game.game
    assert g.restored == {"k1"} and g.clean == {"k1"} and g.read == set() and g.current == "k1"
    assert g.slots == {} and g.rungs == {"k3": 2} and g.cleaned == set() and g.tally == {"placed": 0, "checks": 0, "cleans": 0}
    assert not g.story
    for junk in (None, [], "x", 3, {"slots": []}):
        game.load_state(junk)
        assert game.get_state() == {}


def test_loading_keeps_the_difficulty_the_page_chose():
    fresh("hard")
    game.load_state({})
    assert game.game.difficulty == "hard"
