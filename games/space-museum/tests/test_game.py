"""The engine through `handle`, the way the page uses it, and the save contract."""

import json

import game
from helpers import call, fresh


def test_a_fresh_museum_saves_as_nothing_and_holds_the_starter_set():
    view = fresh()
    assert game.get_state() == {}
    assert view["room"]["name"] == "Atrium" and not view["room"]["lit"]
    assert len(view["objects"]) == 24


def test_meeting_the_brief_lights_the_lamp_and_keeps_it_lit():
    fresh()
    call({"action": "place", "object": "m.s01", "slot": "1"})
    call({"action": "place", "object": "m.s02", "slot": "2"})
    view = call({"action": "place", "object": "m.s07", "slot": "3"})
    assert view["room"]["lit"] and "lamp is lit" in view["message"]
    assert view["room"]["jobs"][0]["note"]
    view = call({"action": "remove", "object": "m.s01"})
    assert view["room"]["lit"] and not view["room"]["jobs"][0]["now"]


def test_refusals_change_nothing():
    fresh()
    call({"action": "place", "object": "m.s01", "slot": "1"})
    before = game.get_state()
    for request in ({"action": "place", "object": "m.f01", "slot": "2"}, {"action": "place", "object": "m.s02", "slot": "9"},
                    {"action": "place", "object": "m.s01", "slot": "1"}, {"action": "place", "object": 5, "slot": 1},
                    {"action": "remove", "object": "m.s02"}, {"action": "room", "id": "r99"}, {"action": "step", "by": 3},
                    {"action": "difficulty", "level": "silly"}):
        assert call(request)["ok"] is False, request
    assert game.get_state() == before
    assert "error" in call({"action": "nothing"})
    assert "error" in json.loads(game.handle("{"))


def test_a_save_round_trips_and_junk_never_breaks_loading():
    fresh()
    call({"action": "room", "id": "r02"})
    for n, oid in enumerate(("m.s07", "m.s08", "m.s09")):
        call({"action": "place", "object": oid, "slot": str(n + 1)})
    saved = game.get_state()
    assert saved["schema"] == 1 and "r02.b" in saved["done"]
    game.load_state(json.loads(json.dumps(saved)))
    assert game.get_state() == saved
    for junk in (None, [], "x", 5, {"layout": [1]}, {"done": "r01.b"}, {"seen": {"s.a.b": 5}}, {"room": {}}, {"new": 3}):
        game.load_state(junk)
        call({"action": "open"})
    game.load_state({"done": ["r99.b", "r01.b", "r01.b", 4]})
    assert game.get_state()["done"] == ["r01.b"]
