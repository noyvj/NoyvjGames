"""GG-30: the opt-in daily boon (two tiny boons, once a day, per device, no streak)."""

import json
import sys

from .fakes import FakeStorage
from .test_difficulty import _Event


def _setup(game_env, day="2026-12-23", stored=None):
    storage = FakeStorage(stored)
    sys.modules["js"].localStorage = storage
    m = game_env.module
    m._today = lambda: day
    m._boon.clear()
    return m, storage


def _click(env, action, container="station-desk"):
    env.elements[container].dispatch("click", _Event(action))


def test_off_by_default_nothing_is_offered(game_env):
    m, _ = _setup(game_env)
    m.render()
    assert m.boon_offer_open() is False
    assert game_env.elements["station-desk"].hidden is True
    assert "Off." in game_env.elements["run-setup-body"].innerHTML


def test_turning_it_on_offers_two_boons_and_a_skip(game_env):
    m, storage = _setup(game_env)
    _click(game_env, "boon-toggle", "run-setup-body")
    desk = game_env.elements["station-desk"]
    assert desk.hidden is False
    for action in ("boon:funds", "boon:monitor", "boon:skip"):
        assert f'data-action="{action}"' in desk.innerHTML
    assert json.loads(storage.data[m.BOON_STORAGE_KEY])["on"] is True


def test_funds_boon_pays_once_and_closes_the_offer(game_env):
    m, _ = _setup(game_env)
    m.set_boon_enabled(True)
    before = game_env.region.funds
    _click(game_env, "boon:funds")
    assert game_env.region.funds == before + m.BOON_FUNDS
    assert m.boon_offer_open() is False
    _click(game_env, "boon:funds")  # a second click the same day does nothing
    assert game_env.region.funds == before + m.BOON_FUNDS
    assert game_env.elements["station-desk"].hidden is True


def test_monitor_boon_makes_monitoring_cheaper_today_only(game_env):
    m, _ = _setup(game_env)
    m.set_boon_enabled(True)
    _click(game_env, "boon:monitor")
    assert m.invest_cost("monitor") == m.INVEST_COST["monitor"] - m.BOON_MONITOR_DISCOUNT
    before = game_env.region.funds
    game_env.invest("monitor")
    assert before - game_env.region.funds == 15
    m._today = lambda: "2026-12-24"  # next day: the discount is gone and a new pick opens
    m.render()
    assert m.invest_cost("monitor") == m.INVEST_COST["monitor"]
    assert m.boon_offer_open() is True


def test_skipping_costs_nothing_and_is_remembered(game_env):
    m, storage = _setup(game_env)
    m.set_boon_enabled(True)
    before = game_env.region.funds
    _click(game_env, "boon:skip")
    assert game_env.region.funds == before
    assert m.boon_offer_open() is False
    assert m.boon_in_run is False
    assert json.loads(storage.data[m.BOON_STORAGE_KEY])["choice"] == "skip"


def test_choice_survives_a_reload_of_the_page(game_env):
    m, storage = _setup(game_env)
    m.set_boon_enabled(True)
    _click(game_env, "boon:monitor")
    m._boon.clear()  # a fresh page reads it back from storage
    m.render()
    assert m.boon_monitor_discount == m.BOON_MONITOR_DISCOUNT


def test_a_broken_stored_record_falls_back_to_off(game_env):
    m, _ = _setup(game_env, stored={"thaw_daily_boon_v1": "{not json"})
    assert m.boon_state() == {"on": False, "day": None, "choice": None}
    m._boon.clear()
    m2, _ = _setup(game_env, stored={"thaw_daily_boon_v1": json.dumps({"on": "yes", "day": 5, "choice": "gold"})})
    assert m2.boon_state() == {"on": False, "day": None, "choice": None}


def test_a_claimed_boon_marks_the_run_unranked_and_is_saved(game_env):
    m, _ = _setup(game_env)
    m.set_boon_enabled(True)
    _click(game_env, "boon:funds")
    assert "a daily boon" in m.unranked_reasons()
    state = json.loads(json.dumps(m.get_state()))
    assert state["boon"] is True and state["unranked"] is True
    m.boon_in_run = False
    m.load_state(state)
    assert m.boon_in_run is True
    del state["boon"]
    m.load_state(state)
    assert m.boon_in_run is False


def test_a_bad_boon_flag_in_a_save_is_named(game_env):
    m, _ = _setup(game_env)
    state = json.loads(json.dumps(m.get_state()))
    state["boon"] = "maybe"
    m.load_state(state)
    assert m.boon_in_run is False
    assert "daily boon flag" in m.load_problems


def test_no_streak_anywhere_in_the_text(game_env):
    m, _ = _setup(game_env)
    m.set_boon_enabled(True)
    text = (game_env.elements["run-setup-body"].innerHTML + game_env.elements["station-desk"].innerHTML).lower()
    assert "no streak" in text
