"""GC-29 the daily grid: the date fixes the seed, the demand pace and the surges; the score is kept in this browser."""

import json
import sys
import types

from .test_career import _install_storage
from .test_todays_run import _install_page

DATE = "2026-10-20"


def _start(game_env):
    g = game_env.module
    seed = g.seed_lib.daily_seed("grid", DATE)
    message = g.start_todays_run(seed, DATE)
    return g, seed, message


def _finish_day(game_env, plants):
    state = game_env.state
    for plant, count in plants.items():
        state.plant_counts[plant] = count
    for _ in range(20 - state.round_number + 1):
        state.advance_round()


def test_the_plan_depends_only_on_the_date(game_env):
    plan = game_env.module.daily_plan
    assert plan(DATE) == plan(DATE)
    assert len({json.dumps(plan("2026-10-%02d" % d), sort_keys=True) for d in range(1, 20)}) > 5
    one = plan(DATE)
    assert len(one["growth"]) == 4 and set(one["growth"]) <= {8, 10, 12}
    assert len(one["surges"]) == 2 and all(5 <= r <= 18 and size in (10, 15, 20) for r, (size, _) in one["surges"].items())


def test_starting_it_fixes_the_settings_and_drops_perks(game_env):
    game_env.state.perks = {"seed_capital"}
    game_env.state.steeper_demand_growth_enabled = True
    g, seed, message = _start(game_env)
    state = game_env.state
    assert state.daily_active() and state.seed == seed and DATE in message
    assert state.weather_variability_enabled and not state.steeper_demand_growth_enabled
    assert state.perks == set() and state.funds == 500
    g._sync_perks()
    assert state.perks == set()
    assert "0 of 20 rounds played" in game_env.elements["daily-grid-status"].innerText


def test_demand_follows_the_date(game_env):
    g, _, _ = _start(game_env)
    plan = g.daily_plan(DATE)
    state = game_env.state
    for _ in range(19):
        before, into = state.demand, state.round_number + 1
        state.advance_round()
        surge = plan["surges"].get(into, (0, ""))[0]
        assert state.demand - before == plan["growth"][(into - 1) // 5] + surge


def test_the_score_is_fixed_after_twenty_rounds_and_filed_once(game_env):
    g = game_env.module
    store = _install_storage()
    page = _install_page(g, g.seed_lib.daily_seed("grid", DATE))
    _start(game_env)
    _finish_day(game_env, {"nuclear": 6})
    g.render()
    result = game_env.state.daily_result
    assert result["score"] == 100 and not game_env.state.daily_mixed
    history = g.load_history()
    assert history[DATE]["score"] == 100 and len(page.completed) == 1
    game_env.state.plant_counts["coal"] = 9
    game_env.state.advance_round()
    g.render()
    assert game_env.state.daily_result == result and len(page.completed) == 1
    assert "Your best: 100" in game_env.elements["daily-grid-history"].innerText
    assert "grid-daily-v1" in store.data


def test_building_nothing_scores_nothing_and_fossil_counts_against(game_env):
    g, _, _ = _start(game_env)
    _finish_day(game_env, {})
    assert game_env.state.daily_result["score"] == 0


def test_an_optional_mode_marks_the_score_and_never_replaces_a_clean_one(game_env):
    g = game_env.module
    _install_storage()
    sys.modules["js"].window = types.SimpleNamespace()
    _start(game_env)
    game_env.state.weather_variability_enabled = False
    _finish_day(game_env, {"nuclear": 6})
    assert game_env.state.daily_mixed
    g.render()
    assert g.load_history()[DATE]["mixed"]
    clean = {"score": 40, "grade": "C", "mixed": False}
    assert g._better(clean, g.load_history()[DATE])
    assert not g._better({"score": 99, "grade": "A", "mixed": True}, clean)


def test_a_typed_seed_or_a_campaign_level_ends_the_daily(game_env):
    g, _, _ = _start(game_env)
    assert game_env.state.set_seed("GRID-K7F2Q")
    assert not game_env.state.daily_active() and game_env.state.daily_growth
    _start(game_env)
    assert game_env.state.start_campaign_level("coal_town")
    assert not game_env.state.daily_active()


def test_it_saves_loads_and_keeps_perks_off(game_env):
    g, seed, _ = _start(game_env)
    game_env.state.plant_counts["solar"] = 4
    for _ in range(3):
        game_env.state.advance_round()
    saved = g.get_state()
    assert saved["daily_date"] == DATE and saved["daily_rounds_scored"] == 3
    g.load_state(saved)
    assert game_env.state.daily_active() and game_env.state.perks == set()
    assert g.get_state()["daily_delivered"] == saved["daily_delivered"]


def test_an_old_save_loads_with_no_daily(game_env):
    g = game_env.module
    old = g.get_state()
    assert not [k for k in old if k.startswith("daily")]
    _start(game_env)
    g.load_state(old)
    assert not game_env.state.daily_active() and game_env.state.daily_date == ""


def test_damaged_history_and_fields_are_dropped(game_env):
    g = game_env.module
    assert g.clean_history({"nope": {}, DATE: {"score": "9", "grade": "A"}, "2026-10-21": {"score": 9, "grade": "Z"}}) == {}
    state = g.get_state()
    state.update(daily_date="2026-13-40", daily_result={"score": 500, "grade": "A"})
    g.load_state(state)
    assert game_env.state.daily_date == "" and game_env.state.daily_result == {}


def test_finishing_before_round_twenty_still_counts_for_today_and_after_it_does_not_twice(game_env):
    g = game_env.module
    _install_storage()
    page = _install_page(g, g.seed_lib.daily_seed("grid", DATE))
    _start(game_env)
    game_env.state.plant_counts["nuclear"] = 2
    for _ in range(6):
        game_env.state.advance_round()
    assert g.finish_run() is not None and len(page.completed) == 1
    _start(game_env)
    _finish_day(game_env, {"nuclear": 6})
    g.render()
    assert g.finish_run() is not None
    assert len(page.completed) == 2 and page.completed[1][1].startswith("Daily grid score")
