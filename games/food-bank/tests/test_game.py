"""The engine through handle(): packing, booking, money, refusals in plain words, undo and restart, seasons opening, the suggestion ladder."""

import pytest

import game
import households
import model
import weeks
from helpers import call, fresh, play


@pytest.mark.parametrize("wid", weeks.ORDER)
def test_every_week_can_be_packed_one_press_at_a_time(wid):
    fresh()
    game.game.s.stamps = {w: 1 for w in weeks.ORDER}          # opens every season for this check
    view = play(wid)
    assert view["week"]["stamp"] == model.PAR and view["week"]["spent"] == weeks.BY_ID[wid]["par"]
    assert len(view["review"]) == len(weeks.BY_ID[wid]["families"])


def test_an_unsafe_food_is_never_packed_and_is_explained():
    fresh()
    game.game.s.stamps = {w: 1 for w in weeks.ORDER}
    week = next(w for w in weeks.ALL if any("nut" in households.BY_ID[f["id"]]["diets"] for f in w["families"]))
    hid = next(f["id"] for f in week["families"] if "nut" in households.BY_ID[f["id"]]["diets"])
    call(action="week", id=week["id"])
    view = call(action="add", family=hid, item="pbutter")
    assert not view["ok"] and "nut allergy" in view["message"] and week["id"] in game.game.s.tried
    assert next(f for f in view["families"] if f["id"] == hid)["size"] == 0
    call(action="restart")
    assert week["id"] not in game.game.s.tried


def test_booking_taking_undo_and_clearing():
    fresh()
    view = call(action="add", family="okafor", item="rice")
    assert view["ok"] and view["week"]["boxes"] == 1
    days = [d["day"] for d in view["families"][0]["days"]]
    view = call(action="schedule", family="okafor", day=days[-1])
    assert view["ok"] and view["families"][0]["day"] == days[-1]
    assert not call(action="schedule", family="okafor", day=days[-1])["ok"]
    assert not call(action="take", family="okafor", item="beans")["ok"]
    assert call(action="take", family="okafor", item="rice")["families"][0]["size"] == 0
    assert call(action="undo")["families"][0]["size"] == 1
    assert call(action="clearfrom", day=1)["week"]["boxes"] == 0
    assert not call(action="clear", family="okafor")["ok"]
    assert not call(action="clearfrom", day=1)["ok"]


def test_money_stops_you_with_the_day_named():
    fresh()
    view = None
    for _ in range(12):
        view = call(action="add", family="okafor", item="chicken")
        if not view["ok"]:
            break
    assert not view["ok"] and "money" in view["message"]
    assert view["week"]["left"] >= 0


def test_seasons_open_at_four_covered_weeks():
    fresh()
    assert not call(action="week", id="w07")["ok"]
    for wid in weeks.ORDER[:4]:
        view = play(wid)
    assert "Autumn Intake is now open" in view["message"]
    assert call(action="week", id="w07")["ok"]


def test_stamps_only_go_up():
    fresh()
    play("w01")
    view = call(action="restart")
    assert view["week"]["stamp"] == model.NONE and view["week"]["best"] == model.PAR


def test_the_ladder_opens_one_step_at_a_time_and_use_puts_the_plan_on():
    fresh()
    assert not call(action="use")["ok"]
    one = call(action="hint")["hint"]
    assert one["nudge"] and not one["hint"]
    two = call(action="hint")["hint"]
    assert two["hint"].startswith("Pack ") and two["ghost"]
    assert call(action="hint")["hint"]["answer"]
    assert not call(action="hint")["ok"]
    view = call(action="use")
    assert view["week"]["stamp"] == model.PAR
    fresh("easy")
    assert call(action="hint")["hint"]["hint"]
    fresh("hard")
    call(action="hint")
    call(action="hint")
    assert not call(action="hint")["ok"] and not call(action="use")["ok"]
    fresh()


@pytest.mark.parametrize("request_json", ["", "nonsense", "[]", "{}", '{"action": "zz"}'])
def test_bad_requests_say_so(request_json):
    assert "error" in game.handle(request_json)


def test_junk_values_are_refused_without_crashing():
    fresh()
    for request in ({"action": "week", "id": 3}, {"action": "step", "by": True}, {"action": "day", "day": 9}, {"action": "day", "day": "1"},
                    {"action": "select", "family": "zz"}, {"action": "add", "family": "okafor", "item": "zz"},
                    {"action": "add", "family": "zz", "item": "rice"}, {"action": "schedule", "family": "okafor", "day": True},
                    {"action": "difficulty", "level": "x"}, {"action": "take", "family": "okafor", "item": None}):
        assert call(**request)["ok"] is False, request
