"""Saves: what is written, that it comes back the same, and that a broken or hostile save never breaks the game."""

import json
import random

import cases
import game
from helpers import call, round_trip, solve, start


def test_a_busy_game_comes_back_exactly():
    start()
    solve("c1n1")
    call({"action": "case", "id": "c2n3"})
    call({"action": "watch", "n": 6})
    call({"action": "frame", "t": 7})
    call({"action": "mark", "who": cases.get("c2n3").actors[0], "t": 3, "room": "bay"})
    call({"action": "answer", "picks": [{"cause": cases.get("c2n3").actors[0], "k": 2}]})
    call({"action": "hint"})
    state = round_trip()
    assert state["schema"] == 1 and state["current"] == "c2n3" and state["cam"] == 6 and state["frame"] == 7
    assert state["work"]["c2n3"]["wrongs"] == 1 and state["work"]["c2n3"]["rungs"] == 1
    assert state["best"]["c1n1"] == {"grade": 0, "few": True}
    assert "first_case" in state["achievements_earned"]
    assert "difficulty" not in state


def test_junk_is_ignored_field_by_field():
    start()
    junk = {
        "current": ["c1n1"], "cam": 40, "frame": True, "looks": -5, "opinion": "yes",
        "best": {"c1n1": {"grade": 9}, "zz": {"grade": 0}, "c1n2": {"grade": 2, "few": "no"}, "c1n3": []},
        "work": {"c1n4": {"marks": {"x|1|coat": 1, "oskar|99|coat": 1}, "wrongs": "3", "cams": [9, "1"], "rungs": 8, "done": True},
                 "nope": {}, "c1n5": 7},
    }
    game.load_state(junk)
    assert game.get_state() == {"best": {"c1n2": {"grade": 2, "few": False}}, "achievements_earned": ["first_case"], "schema": 1}


def test_a_hand_edited_achievement_list_is_not_believed():
    start()
    game.load_state({"achievements_earned": ["whole_night"], "schema": 1})
    assert game.get_state() == {}


def test_loading_anything_at_all_never_raises():
    rng = random.Random(3)
    values = [None, 0, -1, 10 ** 30, "x", [], {}, [1, 2], {"a": 1}, True, 2.5]
    keys = ["current", "cam", "frame", "work", "best", "looks", "opinion", "schema"]
    for value in values:
        game.load_state(value)
    for _ in range(300):
        game.load_state({rng.choice(keys): rng.choice(values + [{"c1n1": rng.choice(values)}]) for _ in range(4)})
        json.dumps(game.get_state())
        assert call({"action": "open"})["case"]["id"] in cases.BY_ID
    start()
