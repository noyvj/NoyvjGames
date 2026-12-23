"""get_state / load_state: JSON-clean, never negative, only what differs, and safe against any bad input."""

import json

import game
import messages
from helpers import fresh, h, solve

from shared_state import state_problems


def played():
    fresh()
    solve("n01")
    solve("n05")
    h("jump", id="n02")
    h("decoder", slot=1, name="bits")
    h("read", i=0, letter="M", all=True)
    h("tune", pos=3)
    return game.get_state()


def test_a_save_round_trips_exactly_and_is_clean():
    state = played()
    assert not state_problems(state)
    text = json.dumps(state)
    game.game.__init__()
    game.load_state(json.loads(text))
    assert game.get_state() == state
    v = h("open")
    assert v["bench"]["id"] == "n02" and v["totals"]["decoded"] == 2 and "M" in v["bench"]["output"]


def test_the_solution_is_not_stored_for_filed_messages():
    state = played()
    assert set(state["benches"]) == {"n02"} and state["filed"] == ["n01", "n05"]


def test_junk_falls_back_to_defaults_field_by_field():
    for junk in (None, [], "x", 3, {}, {"filed": "n01"}, {"band": 4, "pos": -3, "captured": "zz", "wrong": {"n01": -1, "zz": 2}},
                 {"benches": {"n01": {"steps": [["bits"]], "read": "ABC"}, "zz": {}}}, {"tally": {"turns": True, "attempts": -4, "hints": 1.5}}):
        game.load_state(junk)
        assert game.get_state() == {}, junk
    game.load_state({"filed": ["n01", "n01", 7, "zz", "n02"], "pos": 50, "captured": "n02"})
    assert game.get_state() == {"filed": ["n01", "n02"], "pos": 50, "captured": "n02", "achievements_earned": ["first_signal"], "schema": 1}


def test_a_saved_reading_keeps_only_letters_in_places_that_are_read():
    msg = messages.BY_ID["n01"]
    n = len(msg["plain"])
    game.load_state({"benches": {"n01": {"steps": [["bits", {}], ["shift", {"shift": 99}]], "read": "Z" * n}}})
    bench = game.game.benches["n01"]
    assert bench["steps"] == [["bits", {}], ["shift", {"shift": 0}]]
    assert bench["read"] == "".join("Z" if c.isalpha() else "_" for c in msg["plain"])
    game.load_state({"benches": {"n01": {"read": "a" * n}}})
    assert game.game.benches == {}


def test_old_saves_with_unknown_fields_load_and_a_future_band_stays_shut():
    game.load_state({"schema": 9, "new_field": 1, "filed": ["n01"], "band": 4})
    assert game.game.band == 0 and game.game.filed == ["n01"]
