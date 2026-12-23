"""The save contract: a fresh game is {}, everything round-trips, and a broken or tampered save never crashes or cheats."""

import json

import game
import pytest
import robots
from test_game_handle import ask, fix_current


@pytest.fixture(autouse=True)
def fresh():
    ask(action="reset")
    yield
    ask(action="reset")


def round_trip():
    data = json.loads(json.dumps(game.get_state()))
    ask(action="reset")
    game.load_state(data)
    assert game.get_state() == data
    return data


def test_a_fresh_shop_saves_as_nothing():
    assert game.get_state() == {}


def test_progress_round_trips_exactly():
    fix_current()
    ask(action="pick", robot=robots.ORDER[1])
    ask(action="press", cmd=1)
    ask(action="plug", bay=0, socket=0, port=1)
    data = round_trip()
    assert data["fixed"] == [robots.ORDER[0]] and data["cur"] == robots.ORDER[1] and data["schema"] == 1
    assert data["attempts"][robots.ORDER[1]]["n"] == 1 and data["attempts"][robots.ORDER[1]]["w"] == 1
    assert ask(action="open")["robot"]["log"]


def walk(value):
    if isinstance(value, dict):
        for v in value.values():
            yield from walk(v)
    elif isinstance(value, list):
        for v in value:
            yield from walk(v)
    else:
        yield value


def test_achievements_are_written_to_the_save_and_never_read_back():
    fix_current()
    assert "first_repair" in game.get_state()["achievements_earned"]
    game.load_state({"achievements_earned": ["all_gifts"]})
    assert game.get_state() == {}


def test_the_state_is_json_clean_and_never_negative():
    fix_current()
    ask(action="press", cmd=0)
    ask(action="test")
    data = game.get_state()
    json.dumps(data, allow_nan=False)
    assert all(v >= 0 for v in walk(data) if isinstance(v, (int, float)))


@pytest.mark.parametrize("data", [None, 5, "x", [], {"fixed": "pip"}, {"attempts": []}, {"tally": []}, {"cur": "nope"},
                                  {"attempts": {"pip": {"c": [[0, 0, 0]], "n": -4, "log": [{"c": [9], "r": []}]}}},
                                  {"attempts": {"pip": {"c": "012", "p": [{"0": "inverter"}], "log": "x"}}},
                                  {"tags": ["pip"], "clean": ["pip"]}])
def test_rubbish_loads_to_something_safe(data):
    game.load_state(data)
    assert ask(action="open")["ok"]
    state = game.get_state()
    assert state.get("fixed", []) == [] and state.get("tags", []) == [] and "attempts" not in state


def test_a_saved_part_cannot_exceed_the_bin():
    game.load_state({"attempts": {"pip": {"p": [{"0": "bypass", "7": "inverter", "x": "buffer"}]}}})
    assert ask(action="open")["robot"]["bays"][0]["parts"] == ["", "", ""]


def test_a_long_log_is_cut_to_the_newest_entries():
    for _ in range(130):
        ask(action="press", cmd=0)
    data = round_trip()
    assert len(data["attempts"]["pip"]["log"]) == 120 and data["attempts"]["pip"]["n"] == 130


def test_loading_redraws_nothing_outside_a_browser():
    game.load_state({})
    assert ask(action="open")["ok"]
