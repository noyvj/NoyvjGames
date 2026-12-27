"""The engine as the page uses it: sending, missing, the clock, hints, speeds, patches."""

import json

import belt
import game
from helpers import fresh, h, play, right_bin, send, wrong_bin


def test_a_practice_shift_starts_at_once_and_a_timed_one_waits_for_the_player():
    fresh("practice")
    dock = h("start", shift="e1")["dock"]
    assert dock["active"] and not dock["waiting"] and dock["parcel"] and dock["limit_ms"] == 0
    fresh("normal")
    dock = h("start", shift="e1")["dock"]
    assert dock["waiting"] == "ready" and dock["parcel"] is None and dock["limit_ms"] == 0
    assert not h("sort", bin="stores", parcel=0)["ok"], "nothing can be sent before the clock starts"
    dock = h("next")["dock"]
    assert dock["parcel"] and dock["limit_ms"] == 7000


def test_a_right_send_counts_and_moves_straight_on():
    fresh()
    h("start", shift="e2")
    view = send(True)
    assert view["ok"] and view["feedback"]["right"] and view["dock"]["number"] == 2 and not view["dock"]["waiting"]
    assert view["stats"]["sorted"] == 1 and view["stats"]["practice"] == 1 and view["stats"]["streak"] == 1


def test_a_wrong_send_names_the_line_waits_and_loses_nothing():
    fresh()
    h("start", shift="e2")
    send(True)
    view = send(False)
    assert view["ok"] and not view["feedback"]["right"]
    assert "catch net" in view["message"] and "Line %d applies" % view["feedback"]["line"] in view["message"]
    assert view["dock"]["waiting"] == "miss" and view["dock"]["parcel"] is None and view["dock"]["number"] == 3
    assert view["stats"]["sorted"] == 1 and view["stats"]["streak"] == 0 and view["stats"]["best_streak"] == 1
    assert h("next")["dock"]["parcel"]
    send(True)
    assert game.game.tally["recovered"] == 1


def test_a_late_press_or_a_stale_clock_is_ignored():
    fresh("normal")
    h("start", shift="e1")
    h("next")
    assert not h("sort", bin="stores", parcel=3)["ok"]
    assert not h("timeout", parcel=1)["ok"]
    assert not h("sort", bin="cupboard", parcel=0)["ok"]
    assert game.game.run["index"] == 0 and game.game.tally["missed"] == 0
    view = h("timeout", parcel=0)
    assert view["ok"] and "cycled first" in view["message"] and view["dock"]["waiting"] == "miss"


def test_practice_has_no_clock_to_run_out():
    fresh("practice")
    h("start", shift="e1")
    assert not h("timeout", parcel=0)["ok"]


def test_the_suggestion_ladder_stops_the_clock_and_gives_the_line_then_the_door():
    fresh("faster")
    h("start", shift="n3")
    h("next")
    answer = right_bin()
    one = h("hint")["dock"]
    assert one["limit_ms"] == 0 and one["hint"]["rung"] == 1 and not one["hint"]["bin"]
    assert sum(1 for row in one["card"] if row["lit"] == "hint") == 1
    assert not h("timeout", parcel=0)["ok"]
    two = h("hint")["dock"]
    assert two["hint"]["bin"] == answer and not two["hint"]["can_ask"]
    assert not h("hint")["ok"]
    view = h("sort", bin=answer, parcel=0)
    assert view["feedback"]["right"] and view["dock"]["limit_ms"] == belt.limit_ms("n3", "faster")


def test_changing_speed_mid_shift_never_starts_a_clock_under_a_parcel():
    fresh("practice")
    h("start", shift="e1")
    view = h("speed", level="faster")
    assert view["dock"]["waiting"] == "ready" and view["dock"]["parcel"] is None
    view = h("speed", level="practice")
    assert view["dock"]["parcel"] and not view["dock"]["waiting"]
    assert not h("speed", level="ludicrous")["ok"] and game.speed == "practice"


def test_finishing_gives_the_patch_and_a_clean_shift_gives_the_star():
    fresh()
    view = play("e1", misses=(0,))
    assert view["finished"] and not view["dock"]["active"]
    summary = view["summary"]
    assert summary["title"] == "Shift done: 11 of 12 sent the right way." and len(summary["misses"]) == 1
    assert summary["misses"][0]["line"] in (1, 2) and summary["misses"][0]["chosen"]
    assert game.game.patches == {"e1": {"star": False, "timed": False}}
    view = play("e1")
    assert game.game.patches == {"e1": {"star": True, "timed": False}}
    play("e1", misses=(2,))
    assert game.game.patches["e1"]["star"], "a star is never taken back"
    assert view["board"][0]["shifts"][0]["star"]


def test_a_missed_last_parcel_still_finishes():
    fresh()
    view = play("e1", misses=(11,))
    assert view["finished"] and view["summary"]["misses"] and game.game.run is None


def test_only_a_clock_on_every_parcel_marks_the_patch_as_timed():
    fresh("slower")
    play("e1")
    assert game.game.patches["e1"]["timed"]
    fresh("slower")
    h("start", shift="e1")
    h("next")
    h("hint")
    for _ in range(belt.PER_SHIFT):
        send(True)
    assert not game.game.patches["e1"]["timed"]
    fresh("practice")
    h("start", shift="e1")
    send(True)
    h("speed", level="slower")
    for _ in range(belt.PER_SHIFT - 1):
        send(True)
    assert not game.game.patches["e1"]["timed"]


def test_leaving_keeps_counts_and_bad_requests_are_refused():
    fresh()
    h("start", shift="m1")
    send(True)
    view = h("leave")
    assert not view["dock"]["active"] and view["stats"]["sorted"] == 1
    assert not h("start", shift="zz")["ok"] and not h("start", shift=4)["ok"] and not h("leave")["ok"]
    assert json.loads(game.handle("not json")) == {"error": "bad request"}
    assert "error" in h("fly")


def test_the_view_never_prints_the_answer_before_a_suggestion():
    fresh()
    dock = h("start", shift="e4")["dock"]
    assert all(not row["lit"] for row in dock["card"]) and not dock["hint"]["bin"] and not dock["hint"]["text"]
    assert wrong_bin() != right_bin()
