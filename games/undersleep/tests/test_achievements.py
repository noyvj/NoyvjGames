"""Achievements and suggestions."""

import json

import achievements
import game
import hints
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


def earned():
    return set(achievements.earned())


def test_ordinary_play_earns_the_everyday_ones():
    call(action="reset")
    assert not earned()
    live(12)
    assert {"lights_out", "predictable", "metronome"} <= earned()
    assert call(action="open")["achievements_summary"]["done"] >= 3


def test_the_one_moment_ones_are_reachable():
    call(action="reset")
    call(action="clear_plan")
    call(action="add", kind="sleep", start=1350, length=480)
    call(action="add", kind="nap", start=810, length=30)
    call(action="run")
    if call(action="open")["pending"]:
        call(action="choose", i=0)
    assert "power_nap" in earned()
    for kind in ("sleep",):
        pass
    call(action="clear_plan")
    for kind, start, length in (("sleep", 0, 720), ("hobby", 720, 300), ("work", 1020, 420)):
        assert call(action="add", kind=kind, start=start, length=length)["ok"]
    live(1)
    assert "full_ring" in earned()


def test_a_rough_day_and_doomscrolling_can_be_reached():
    call(action="reset")
    call(action="clear_plan")
    for kind, start, length in (("work", 0, 600), ("work", 600, 420), ("friends", 1020, 120), ("scroll", 1140, 240)):
        assert call(action="add", kind=kind, start=start, length=length)["ok"]
    live(6)
    assert {"rough_day", "doomscroller"} <= earned()


def test_hints_climb_and_the_last_step_applies():
    call(action="reset")
    call(action="clear_plan")
    out = call(action="hint")
    assert out["hint"]["nudge"] and not out["hint"]["hint"]
    call(action="hint")
    out = call(action="hint")
    assert out["hint"]["apply"]
    out = call(action="apply_hint")
    assert out["ok"] and any(b["kind"] == "sleep" for b in out["blocks"])


def test_following_suggestions_reaches_a_day_with_nothing_left_to_fix():
    call(action="reset")
    call(action="clear_plan")
    for _ in range(10):
        if not call(action="apply_hint")["ok"]:
            break
    assert hints.idea("you", __import__("runs").current("you"))[2] is None


def test_the_saved_list_for_the_hub_is_not_read_back():
    call(action="reset")
    live(1)
    state = json.loads(json.dumps(game.get_state()))
    assert "lights_out" in state["achievements_earned"]
    game.load_state({"achievements_earned": ["legacy"]})
    assert "legacy" not in earned()
    game.load_state(state)
    assert json.loads(json.dumps(game.get_state())) == state
