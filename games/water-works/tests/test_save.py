"""The save contract: round trips, and a damaged or hand-edited save is checked piece by piece."""

import json

import game
import valleys
from helpers import call, fresh, play


def round_trip():
    saved = json.loads(json.dumps(game.get_state()))
    game.load_state(saved)
    return saved


def test_a_save_round_trips_exactly():
    fresh()
    for valley_id in valleys.ORDER[:6]:
        play(valley_id)
    call(action="valley", id="v09")
    call(action="buy", item="a")
    call(action="hint")
    before = call(action="open")
    saved = round_trip()
    assert game.get_state() == saved
    after = call(action="open")
    for key in ("valley", "totals", "chapters", "book", "achievements", "hint", "atlas"):
        assert after[key] == before[key], key
    assert saved["schema"] == 1 and saved["current"] == "v09" and "achievements_earned" in saved


def test_a_stamp_is_earned_again_from_its_plan_not_taken_on_trust():
    fresh()
    game.load_state({"records": {"v01": {"stamp": {"buy": [], "dials": {}}, "both": {"buy": [], "dials": {}}},
                                 "v02": {"stamp": dict(valleys.BY_ID["v02"]["fair"]), "cheap": "no"}},
                     "stamps": {"v03": 3}, "achievements_earned": ["all_fair"]})
    view = call(action="open")
    assert view["totals"]["settled"] == 1 and view["totals"]["fair"] == 1
    assert [a["id"] for a in view["achievements"] if a["earned"]] == ["first_water", "settled"]


def test_junk_never_breaks_the_load():
    for junk in (None, 3, "x", [], {"current": 9, "drafts": 4, "records": [], "tally": -1, "rungs": {"v01": 99, "zz": 1}, "water": "yes"},
                 {"drafts": {"v01": {"buy": ["a", "a", "zz"], "dials": {"a": "50"}}, "zz": {}}, "records": {"v01": 5}},
                 {"current": "v30"}, {"tally": True}):
        game.load_state(junk)
        view = call(action="open")
        assert view["valley"]["id"] == "v01" and view["totals"]["settled"] == 0
    game.load_state({"drafts": {"v01": {"buy": ["a", "a", "zz"], "dials": {"a": 55}}}})
    assert game.get_state() == {"drafts": {"v01": {"buy": ["a"], "dials": {"a": 50}}}, "schema": 1}


def test_a_locked_valley_is_not_restored_as_the_current_one():
    fresh()
    game.load_state({"current": "v20"})
    assert call(action="open")["valley"]["id"] == "v01"
    call(action="reset")
    assert game.get_state() == {}
