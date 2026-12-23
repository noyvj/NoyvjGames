"""GG-29: Scout / Builder / Gambler starting loadouts for Region A, unlocked through achievements."""

import json
import sys

from .fakes import FakeStorage
from .test_difficulty import _Event


def _click(env, action):
    env.elements["run-setup-body"].dispatch("click", _Event(action))


def _unlock(m, *keys):
    m._unlocked_loadouts.update(keys)


def test_none_chosen_by_default_and_nothing_is_saved(game_env):
    m = game_env.module
    assert m.loadout is None
    assert game_env.region.loadout_dampening == 0.0
    assert "loadout" not in m.get_state()


def test_scout_is_open_from_the_start_the_others_are_locked(game_env):
    m = game_env.module
    assert m.loadout_available("scout")
    assert not m.loadout_available("builder")
    assert not m.loadout_available("gambler")
    assert m.choose_loadout("builder") is False
    html = game_env.elements["run-setup-body"].innerHTML
    assert "Unlocks with: All Three Fronts" in html
    assert "Unlocks with: The Tipping Point" in html


def test_scout_trades_funds_for_a_head_start(game_env):
    m = game_env.module
    assert m.choose_loadout("scout")
    assert game_env.region.funds == m.STARTING_FUNDS - 20
    assert abs(game_env.region.feedback_dampening_fraction() - 0.04) < 1e-9
    assert m.loadout == "scout"


def test_builder_and_gambler_once_unlocked(game_env):
    m = game_env.module
    _unlock(m, "builder", "gambler")
    assert m.choose_loadout("builder")
    assert game_env.region.funds == m.STARTING_FUNDS + 60
    assert game_env.region.feedback_dampening_fraction() == 0.0


def test_gambler_deficit_is_clamped_and_covered_by_investment(game_env):
    m = game_env.module
    _unlock(m, "gambler")
    assert m.choose_loadout("gambler")
    r = game_env.region
    assert r.funds == m.STARTING_FUNDS + 90
    assert r.feedback_dampening_fraction() == 0.0  # never negative
    r.invest("preserve")
    assert abs(r.feedback_dampening_fraction() - (m.DAMPENING_PER_PRESERVE_UNIT - 0.06)) < 1e-9


def test_only_one_loadout_and_only_before_investing(game_env):
    m = game_env.module
    assert m.choose_loadout("scout")
    assert m.choose_loadout("scout") is False
    m2 = m
    m2.runstate.loadout = None
    m2.region.loadout_dampening = 0.0
    game_env.invest("output")
    assert m.can_choose_loadout() is False
    assert m.choose_loadout("scout") is False


def test_it_stacks_with_the_policy_stance(game_env):
    m = game_env.module
    assert m.region.choose_policy_stance("mitigation")
    assert m.choose_loadout("scout")
    assert abs(game_env.region.feedback_dampening_fraction() - 0.10) < 1e-9


def test_achievements_unlock_loadouts_and_the_unlock_is_kept_on_the_device(game_env):
    m = game_env.module
    storage = FakeStorage()
    sys.modules["js"].localStorage = storage
    m._unlocks_read.clear()
    game_env.region.funds = 1000
    for category in ("output", "preserve", "monitor"):
        game_env.invest(category)
    assert "triple_threat" in m.achievement_ids_earned()
    assert m.record_loadout_unlocks() == []  # the redraw after the investments already recorded it
    assert json.loads(storage.data[m.LOADOUT_UNLOCKS_KEY]) == ["builder"]
    m._unlocked_loadouts.clear()
    m._unlocks_read.clear()
    m.load_loadout_unlocks()
    assert m.loadout_available("builder")


def test_a_broken_stored_unlock_list_is_ignored(game_env):
    m = game_env.module
    sys.modules["js"].localStorage = FakeStorage({"thaw_loadout_unlocks_v1": json.dumps(["scout", "gambler", 7, "nope"])})
    m.load_loadout_unlocks()
    assert m._unlocked_loadouts == {"gambler"}  # scout has no unlock; unknown and non-string entries are dropped


def test_save_round_trip_old_save_and_bad_value(game_env):
    m = game_env.module
    m.choose_loadout("scout")
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["loadout"] == "scout"
    m.runstate.loadout = None
    m.region.loadout_dampening = 0.0
    m.load_state(saved)
    assert m.loadout == "scout" and abs(m.region.loadout_dampening - 0.04) < 1e-9
    del saved["loadout"]
    m.load_state(saved)
    assert m.loadout is None and m.region.loadout_dampening == 0.0
    saved["loadout"] = "wizard"
    m.load_state(saved)
    assert m.loadout is None and "loadout" in m.load_problems


def test_clicking_the_button_picks_it(game_env):
    m = game_env.module
    _click(game_env, "loadout:scout")
    assert m.loadout == "scout"
    html = game_env.elements["run-setup-body"].innerHTML
    assert 'data-action="loadout:scout" title=' in html and "Scout loadout chosen" in html


def test_the_rate_breakdown_still_adds_up_with_a_loadout(game_env):
    m = game_env.module
    m.choose_loadout("scout")
    game_env.region.temperature = m.MELT_THRESHOLD + 5
    b = m.rate_breakdown(game_env.region)
    assert abs(b["total"] - game_env.region.current_rise_rate()) < 1e-9
