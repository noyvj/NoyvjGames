"""The save contract: get_state() is small plain JSON, load_state() takes any junk without breaking and gives the same game back."""

import json

import game
import orders
from helpers import fresh, h, serve


def test_a_played_bakery_survives_a_save_and_a_load():
    fresh()
    serve("a1")
    h("slip", id="a3")
    h("flip", row=0, i=0)
    saved = json.loads(json.dumps(game.get_state()))
    assert saved["served"] == ["a1"] and saved["current"] == "a3"
    fresh()
    assert game.get_state() == {}
    game.load_state(saved)
    assert game.get_state() == saved
    v = h("open")
    assert v["counter"]["id"] == "a3" and v["counter"]["rows"][0]["binary"] == "1000" and v["totals"]["served"] == 1
    h("slip", id="a1")
    assert h("open")["counter"]["done"]


def test_junk_saves_fall_back_field_by_field():
    fresh()
    for junk in (None, [], "x", 7, {"served": "a1"}, {"current": 3, "work": {"a1": {"s": ["11"]}}}, {"work": {"a1": {"s": ["2222"]}, "zz": 1}},
                 {"served": ["a1", "a1", "nope", 4], "best": {"a1": -1, "a2": 3}, "tally": {"flips": "many"}}):
        game.load_state(junk)
        assert h("open")["ok"]
    game.load_state({"served": ["a1", "a1", "nope", 4], "first_ring": ["a2"]})
    assert game.get_state()["served"] == ["a1"] and "first_ring" not in game.get_state()
    game.load_state({"work": {"a1": {"s": ["1111"], "d": True}}})
    assert not h("open")["counter"]["done"], "a saved 'done' is only believed when the switches really fill the slip"
    assert set(orders.BY_ID) >= set(game.get_state().get("work", {}))
