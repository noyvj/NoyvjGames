"""Money, things, jobs, seasons, habits and retiring. Nothing is lost by buying."""

import json

import game
import shop
from world import S


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def live(days):
    out = None
    for _ in range(days):
        out = call(action="run")
        if out["pending"]:
            out = call(action="choose", i=0)
    return out


def test_everything_can_be_bought_in_a_reasonable_number_of_days():
    call(action="reset")
    live(30)
    for item in list(shop.UPGRADES) + list(shop.UNLOCKS):
        out = call(action="buy", id=item)
        assert out["ok"], (item, out["message"])
    assert len(S["owned"]) == len(shop.UPGRADES) + len(shop.UNLOCKS)
    assert any(p["kind"] == "bath" for p in call(action="open")["palette"])


def test_buying_twice_or_too_poor_is_refused():
    call(action="reset")
    assert not call(action="buy", id="mattress")["ok"]
    live(10)
    assert call(action="buy", id="kettle")["ok"]
    assert not call(action="buy", id="kettle")["ok"]


def test_the_office_fixes_weekdays_and_leaves_weekends():
    call(action="reset")
    live(3)
    assert call(action="buy", id="office")["ok"]
    out = call(action="workplace", id="office")
    assert any(b["i"] == -1 and b["kind"] == "work" for b in out["blocks"]) and out["hidden"]
    live(2)
    assert not any(b["i"] == -1 for b in call(action="open")["blocks"])


def test_retiring_needs_days_and_keeps_the_home():
    call(action="reset")
    assert not call(action="retire")["ok"]
    live(14)
    call(action="buy", id="kettle")
    out = call(action="retire")
    assert out["ok"] and out["day"] == 1 and out["shop"]["legacy"] == 1 and "kettle" in S["owned"]
    assert call(action="habit", id="nap")["ok"] and not call(action="habit", id="cook")["ok"]


def test_the_room_has_six_spots():
    call(action="reset")
    for item in ("photo", "cactus", "lights", "bear"):
        assert call(action="place", id=item)["ok"]
    assert not call(action="place", id="radio")["ok"]
    assert call(action="place", id="mug")["ok"] and call(action="place", id="radio")["ok"]
    state = json.loads(json.dumps(game.get_state()))
    game.load_state(state)
    assert json.loads(json.dumps(game.get_state())) == state


def test_sandbox_and_challenges_offer_every_block():
    call(action="reset")
    S["mode"] = "sandbox"
    assert any(p["kind"] == "deep" for p in call(action="open")["palette"])
