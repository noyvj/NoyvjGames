"""The sandbox and the two challenges can each be finished, and never fail."""

import json

import achievements
import game


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def live(days):
    out = None
    for _ in range(days):
        out = call(action="run")
        if out["pending"]:
            out = call(action="choose", i=0)
    return out


def test_the_night_shift_week_completes_with_the_day_given():
    call(action="reset")
    out = call(action="set_mode", id="shift")
    assert any(b["i"] == -1 for b in out["blocks"]) and not out["hidden"]
    out = live(7)
    assert "complete" in out["challenge"] and "shift_worker" in achievements.earned()


def test_jet_lag_comes_home_by_keeping_usual_times():
    call(action="reset")
    out = call(action="set_mode", id="jetlag")
    assert "minutes from home" in out["challenge"]
    out = live(14)
    assert out["challenge"] == "The clock is home." and "jet_lagged" in achievements.earned()


def test_the_sandbox_is_free_and_the_ordinary_run_is_untouched():
    call(action="reset")
    live(2)
    money = call(action="open")["shop"]["output"]
    call(action="set_mode", id="sandbox")
    out = live(3)
    assert out["shop"]["open"] is False and any(p["kind"] == "deep" for p in out["palette"])
    out = call(action="set_mode", id="days")
    assert out["day"] == 3 and out["shop"]["output"] == money
    assert not call(action="restart")["ok"]
    state = json.loads(json.dumps(game.get_state()))
    game.load_state(state)
    assert json.loads(json.dumps(game.get_state())) == state
