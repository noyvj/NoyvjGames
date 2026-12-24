"""Milestone 2: the counter through handle(): flipping, ringing, moving around the spike."""

import json

import game
import orders
from helpers import fresh, h, serve


def test_a_fresh_bakery_starts_on_slip_one_with_every_switch_off():
    v = fresh()
    assert v["counter"]["id"] == "a1" and v["counter"]["title"] == "Make 2" and not v["counter"]["done"]
    assert all(not t["on"] and t["word"] == "Off" for t in v["counter"]["rows"][0]["trays"])
    assert v["totals"] == {**v["totals"], "served": 0, "total": orders.TOTAL, "flips": 0}
    assert game.get_state() == {}


def test_flipping_the_right_tray_and_ringing_serves_the_slip():
    fresh()
    v = h("flip", row=0, i=2)
    assert v["ok"] and v["counter"]["made"] == 2 and v["counter"]["rows"][0]["binary"] == "0010" and v["counter"]["flips"] == 1
    v = h("ring")
    assert v["ok"] and v["counter"]["done"] and v["counter"]["thanks"] and v["totals"]["served"] == 1
    assert not h("flip", row=0, i=0)["ok"], "a served order is locked until Make it again"
    assert not h("ring")["ok"]
    v = h("clear")
    assert not v["counter"]["done"] and v["counter"]["served"] and v["counter"]["made"] == 0 and v["totals"]["served"] == 1


def test_a_wrong_ring_costs_nothing():
    fresh()
    h("flip", row=0, i=0)
    v = h("ring")
    assert not v["ok"] and "8" in v["message"] and "Nothing is lost" in v["message"]
    assert v["totals"]["served"] == 0 and v["counter"]["rows"][0]["binary"] == "1000"


def test_bad_requests_are_refused_gently():
    fresh()
    for request in ({"action": "flip", "row": 3, "i": 0}, {"action": "flip", "row": 0, "i": 9}, {"action": "flip", "row": True, "i": 0},
                    {"action": "slip", "id": "zz"}, {"action": "chapter", "number": 99}):
        v = h(request.pop("action"), **request)
        assert v["ok"] is False and v["message"]
    assert "error" in h("dance")
    assert "error" in json.loads(game.handle("not json"))


def test_moving_around_the_spike_and_next_skips_served_slips():
    fresh()
    assert h("chapter", number=2)["spike"]["title"] == "Six Trays"
    assert h("slip", id="b3")["counter"]["id"] == "b3"
    serve("a2")
    h("slip", id="a1")
    assert h("next")["counter"]["id"] == "a3"
    h("slip", id=orders.ALL[-1]["id"])
    assert h("next")["counter"]["id"] == "a1"


def test_every_slip_can_be_served_through_the_page_actions():
    fresh()
    for order in orders.ALL:
        v = serve(order["id"])
    assert v["totals"]["served"] == orders.TOTAL
