"""The save contract: get_state() / load_state() round trip, and a bad save never breaks anything."""

import json

import game


def do(**request):
    return json.loads(game.handle(json.dumps(request)))


def build_something():
    do(action="reset")
    for kind in ("battery", "switch", "lamp"):
        do(action="place", kind=kind)
    for a, b in (("0a", "1a"), ("1b", "2a"), ("2b", "0b")):
        do(action="wire", a=a, b=b)
    do(action="toggle", slot=1)


def test_round_trip_through_json():
    build_something()
    saved = json.loads(json.dumps(game.get_state()))
    do(action="reset")
    assert do(action="open")["used"] == 0
    game.load_state(saved)
    view = do(action="open")
    assert view["used"] == 3 and view["wires"] == 3 and view["cards"][2]["word"] == "bright"
    assert game.get_state() == saved


def test_nonsense_saves_are_ignored():
    for junk in (None, 5, [], {"board": 7, "met": "x", "jobs": {"a": 1}, "hints": [], "built": ["a", 2.5], "job": 9, "flags": [None]},
                 {"board": "0:lamp:9|", "met": ["lamp", "warp"]}):
        game.load_state(junk)
        assert "svg" in do(action="open")
    assert game.bench.met == {"lamp"}


def test_a_held_button_is_up_again_after_loading():
    game.load_state({"board": "0:button::c|"})
    assert do(action="open")["cards"][0]["closed"] is False
