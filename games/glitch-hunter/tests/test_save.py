"""The save: it round-trips, and everything in it is replayed or checked before it is believed."""

import json

import game
import rooms
from helpers import find_all, fresh, h, leave, walk


def round_trip():
    saved = json.loads(json.dumps(game.get_state()))
    fresh()
    game.load_state(saved)
    assert json.loads(json.dumps(game.get_state())) == saved
    return saved


def test_a_game_in_progress_round_trips():
    fresh()
    find_all("r02")
    leave("r09")
    h("signoff")
    h("room", id="r04")
    h("hint")
    h("poke", on=True)
    walk("r04", "R")
    saved = round_trip()
    assert saved["current"] == "r04" and saved["moves"] == "R" and saved["checked"] == ["r09"] and saved["poke"]
    assert saved["rungs"] == {"r04:in_wall": 1} and saved["schema"] == 1


def test_claims_that_do_not_replay_are_dropped():
    fresh()
    game.load_state({"found": {"r01": {"key_spare": "RR", "in_wall": "R"}, "r99": {"key_spare": "R"}, "r04": {"in_wall": "UUUU"}},
                     "left": {"r01": "RR", "r09": "xx"}, "checked": ["r09", "r01"], "rungs": {"r01:key_spare": 9, "bad": 1, "r01:nope": 1},
                     "resets": 50, "poke_found": True, "current": "r99", "moves": "UUU", "achievements_earned": ["all_faults"]})
    assert game.get_state() == {}
    for junk in (None, [], "x", 5, {"found": []}, {"found": {"r01": []}}, {"moves": 7}, {"checked": [["r09"]]}):
        game.load_state(junk)
        assert game.get_state() == {}


def test_a_stored_replay_is_cut_to_the_move_that_broke_the_rule():
    fresh()
    route = rooms.BY_ID["r01"].data["glitches"][0]["route"]
    game.load_state({"found": {"r01": {"key_spare": route + "UU"}}})
    assert game.get_state()["found"]["r01"]["key_spare"] == route


def test_a_way_out_through_a_broken_rule_is_not_a_clean_one():
    fresh()
    game.load_state({"left": {"r01": rooms.BY_ID["r01"].data["glitches"][0]["route"]}, "checked": ["r01"]})
    assert game.get_state() == {}


def test_a_long_attempt_stops_and_keeps_the_log():
    fresh()
    for _ in range(200):
        h("move", dir="R")
        h("move", dir="L")
    out = h("move", dir="R")
    assert not out["ok"] and "very long" in out["message"]
    round_trip()
