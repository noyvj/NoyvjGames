"""The save contract: round trips, and a damaged or hand-edited save is checked piece by piece."""

import json

import game
import weeks
from helpers import call, fresh, play


def round_trip():
    saved = json.loads(json.dumps(game.get_state()))
    game.load_state(saved)
    return saved


def test_a_fresh_game_saves_as_nothing():
    fresh()
    assert game.get_state() == {}


def test_a_save_round_trips_exactly():
    fresh()
    for wid in weeks.ORDER[:5]:
        play(wid)
    call(action="week", id="w08")
    call(action="add", family=weeks.BY_ID["w08"]["families"][0]["id"], item="beans")
    call(action="hint")
    before = call(action="open")
    saved = round_trip()
    assert game.get_state() == saved and saved["schema"] == 1 and saved["current"] == "w08" and "achievements_earned" in saved
    after = call(action="open")
    for key in ("families", "totals", "seasons", "book", "achievements", "hint", "wall"):
        assert after[key] == before[key], key


def test_a_stamp_is_earned_again_from_its_plan_not_taken_on_trust():
    fresh()
    game.load_state({"records": {"w01": {"best": {}, "clean": {}}, "w02": {"best": weeks.BY_ID["w02"]["plan"], "thrift": "no"}},
                     "served": {"w03": {"okafor": {"day": 1, "items": []}}}, "stamps": {"w03": 3}, "achievements_earned": ["all_weeks"]})
    view = call(action="open")
    assert view["totals"]["covered"] == 1 and view["totals"]["families"] == 0
    assert [a["id"] for a in view["achievements"] if a["earned"]] == ["covered"]


def test_junk_never_breaks_the_load():
    for junk in (None, 3, "x", [], {"current": 9, "drafts": 4, "records": [], "served": 2, "tried": 5, "tally": -1, "rungs": {"w01": 99, "zz": 1}},
                 {"drafts": {"w01": {"zz": {}, "okafor": {"day": 99, "items": []}}}, "records": {"w01": 5}, "tried": [["w01"], 3]},
                 {"current": "w30"}, {"tally": True}):
        game.load_state(junk)
        view = call(action="open")
        assert view["week"]["id"] == "w01" and view["totals"]["covered"] == 0
    fresh()


def test_a_locked_week_is_not_restored_as_the_current_one():
    fresh()
    game.load_state({"current": "w20"})
    assert call(action="open")["week"]["id"] == "w01"
    call(action="reset")
    assert game.get_state() == {}
