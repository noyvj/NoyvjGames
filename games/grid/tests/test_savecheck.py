"""QA-2 regressions: a hand-edited save never leaves a grid that cannot be drawn or saved, and a load never keeps the
previous run's supply history."""
import json
import re
from pathlib import Path

import pytest

BAD_CORE = [
    ("round_number", None), ("round_number", "12"), ("round_number", 0), ("demand", None), ("demand", float("nan")),
    ("funds", "lots"), ("funds", float("inf")), ("emissions", [1]), ("lifetime_revenue", {}),
    ("current_clean_streak", None), ("renewable_unlocked", "no"), ("clean_fraction_log", 5),
    ("emissions_history", None), ("plant_counts", None), ("plant_counts", "coal"), ("plant_counts", {"coal": "3"}),
    ("plant_counts", {"coal": -4}), ("plant_counts", {"solar": 10 ** 9}), ("plant_age", {"coal": None}),
    ("cumulative_built", [1]), ("event_log", "x"), ("event_log", [None, {"type": "damage"}]),
    ("last_event", {"type": "damage"}), ("last_event", "x"), ("last_aging_event", {"plant": "fusion"}),
    ("scenario", ["standard"]), ("start_option", ["seed_capital"]), ("grant_offer", {"id": ["x"]}),
    ("last_round_recap", {"round": 1, "aging_plant": []}), ("round_snapshots", [{"round": 1, "plants": {}, "aging_plant": {}}]),
]


BAD_CAREERS = [
    {"best_grade": []}, {"history": [{"scenario": [], "grade": "A"}]}, {"history": [{"scenario": "standard", "grade": {}}]},
    {"history": [{"scenario": "standard", "grade": "A", "whatif": [{"id": []}]}]},
    {"history": [{"scenario": "standard", "grade": "A", "clean": [float("inf")], "funds_series": [float("-inf")]}]},
    {"ghost": {"grade": []}}, {"loadout": []},
]


@pytest.mark.parametrize("career", BAD_CAREERS)
def test_a_damaged_career_loads_instead_of_crashing(game_env, career):
    good = _played(game_env)
    assert game_env.module.load_state(dict(good, career=dict(good["career"], runs=99, **career))) is True
    game_env.toggle_career()
    json.dumps(game_env.module.get_state(), allow_nan=False)


@pytest.mark.parametrize("end", ["min", "max"])
def test_every_sandbox_slider_end_still_draws_and_advances(game_env, end):
    game = game_env.module
    game.sandbox_enter()
    for key, spec in game.SANDBOX_BALANCE.items():
        game_env.state.set_balance(key, spec[end])
    game_env.build("solar")
    game.render()  # revenue 0 divided by zero in the plan table and stopped the redraw
    game_env.advance_round()


def test_leaving_a_campaign_level_in_the_sandbox_stays_in_the_sandbox(game_env):
    game = game_env.module
    game.sandbox_enter()
    game.on_cycle_campaign_level()
    assert game_env.state.campaign_level
    game.on_leave_campaign()
    assert not game_env.state.campaign_level and isinstance(game_env.state, game.SandboxGridState)
    game.on_cycle_scenario()  # crashed with "no attribute 'balance'" when a real grid had slipped in
    assert isinstance(game_env.state, game.SandboxGridState)


@pytest.mark.parametrize("bad", [float("inf"), float("-inf")])
def test_an_infinite_number_in_the_history_is_dropped(game_env, bad):
    good = _played(game_env)
    snapshots = [dict(good["round_snapshots"][0], round=bad)]
    broken = dict(good, demand_response_level=bad, aging_breakdown_count=bad, arbitrage_revenue_total=bad,
                  funds_history=[bad, 1.0], demand_history=[bad], round_snapshots=snapshots)
    assert game_env.module.load_state(broken) is True
    game_env.advance_round()
    json.dumps(game_env.module.get_state(), allow_nan=False)


def test_every_money_line_a_round_hook_books_survives_a_save(game_env):
    booked = set()
    for path in Path(__file__).resolve().parents[1].glob("grid_*.py"):
        booked |= set(re.findall(r'note_money\(state, "(\w+)"', path.read_text(encoding="utf-8")))
    assert booked and booked <= set(game_env.module.RECAP_EXTRA_KEYS)


def test_a_damaged_legacy_line_is_dropped(game_env):
    good = _played(game_env)
    assert game_env.module.load_state(dict(good, legacy_lines=[{"plant": [], "left": 3}])) is True
    assert game_env.state.legacy_lines == []


def _played(env):
    for plant_type in ("coal", "gas", "solar"):
        env.build(plant_type)
    env.advance_round()
    env.advance_round()
    return env.module.get_state()


@pytest.mark.parametrize("key,bad", BAD_CORE)
def test_a_wrong_value_is_dropped_not_adopted(game_env, key, bad):
    good = _played(game_env)
    broken = dict(good, **{key: bad})
    assert game_env.module.load_state(broken) is True
    game_env.module.render()
    game_env.advance_round()
    json.dumps(game_env.module.get_state(), allow_nan=False)
    assert game_env.module.load_state(dict(good)) is True  # and the next good save still loads
    assert game_env.state.round_number == good["round_number"] and game_env.state.plant_counts == good["plant_counts"]


@pytest.mark.parametrize("payload", [None, "save", 7, [1, 2]])
def test_something_that_is_not_a_save_is_refused_and_changes_nothing(game_env, payload):
    before = _played(game_env)
    assert game_env.module.load_state(payload) is False
    assert game_env.module.get_state() == before


def test_a_good_save_is_untouched_by_the_check(game_env):
    good = _played(game_env)
    cleaned = game_env.module.clean_core_fields(good)
    assert cleaned == good


def test_loading_a_save_clears_the_supply_history_of_the_run_on_screen(game_env):
    good = _played(game_env)
    game_env.advance_round()
    assert game_env.state.capacity_history
    game_env.module.load_state(good)
    assert game_env.state.capacity_history == []
    game_env.advance_round()
    assert len(game_env.state.capacity_history) == 1
