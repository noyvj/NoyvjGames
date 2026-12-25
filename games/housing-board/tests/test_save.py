"""The shared save widget's contract: get_state() out, load_state() back in, and nothing in a tampered save is believed."""

import json

import game
import rounds
import rules
from helpers import call, fresh, play
from shared_state import state_problems
from voices import VOICE_IDS


def saved():
    return json.loads(json.dumps(game.get_state()))


def test_round_trip_keeps_plans_stamps_notes_and_counts():
    fresh()
    for v in VOICE_IDS:
        call(action="hear", voice=v)
    for rid in ("r01", "r02", "r03", "r04", "r07"):
        play(rid)
    call(action="hint")
    call(action="restart")
    call(action="round", id="r08")
    call(action="hint")
    before_view = call(action="open")
    data = saved()
    assert data["schema"] == 1 and "achievements_earned" in data and state_problems(data) == []
    fresh()
    game.load_state(data)
    after = call(action="open")
    assert saved() == data
    assert after["totals"] == before_view["totals"] and after["round"] == before_view["round"] and after["chapters"] == before_view["chapters"]
    assert after["casebook"] == before_view["casebook"]


def test_a_tampered_save_earns_nothing():
    fresh()
    junk = {"current": "r30", "records": {"r01": [{"x": "y"}, 3], "r02": "yes", "r99": []}, "drafts": {"r01": {"nowhere": "penn"}},
            "tally": -5, "resets": True, "heard": {"r01": ["mayor"], "r02": 3}, "fair": "yes", "rungs": {"r01": 9, "r02": True},
            "achievements_earned": ["all_thirty"], "stamps": {"r01": 3}}
    game.load_state(junk)
    view = call(action="open")
    assert view["round"]["id"] == "r01" and view["totals"]["settled"] == 0 and view["totals"]["tally"] == 0
    assert game.get_state() == {}
    for bad in (None, [], "x", 5, {"records": [1]}, {"drafts": {"r01": [1]}}):
        game.load_state(bad)
        assert game.get_state() == {}


def test_a_stored_plan_is_judged_again():
    fresh()
    play("r02")
    data = saved()
    assert data["records"]["r02"]
    data["records"]["r02"] = [rules.obvious(rounds.BY_ID["r02"])]          # the first idea is not an accepted plan
    game.load_state(data)
    assert call(action="open")["totals"]["settled"] == 0
