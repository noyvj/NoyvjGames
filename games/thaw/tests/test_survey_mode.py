"""GG-6: survey mode (hidden permafrost ground per region). Optional, off by default; changes nothing when off."""

import json
import types

import pytest


class _T:
    def __init__(self, action):
        self.a = action

    def closest(self, _s):
        return self

    def getAttribute(self, _n):
        return self.a


def _click(env, action):
    env.elements["station-desk"].dispatch("click", types.SimpleNamespace(target=_T(action)))


def _setup_click(env, action):
    env.elements["run-setup-body"].dispatch("click", types.SimpleNamespace(target=_T(action)))


def test_off_means_every_region_is_exactly_one(game_env):
    """The core numbers themselves are pinned by test_golden_core_numbers.py; this checks the factors behind them."""
    m = game_env.module
    for r in (m.region, m.region_b, m.region_c, m.region_d):
        assert r.carbon_density == 1.0 and r.income_factor == 1.0
    assert m.survey == {"on": False, "seed": 0, "revealed": []}
    assert "survey" not in m.get_state() and "survey mode" not in m.unranked_reasons()
    assert game_env.elements["station-desk"].innerHTML == ""
    # switching it on and off again leaves the game exactly as it was
    assert m.set_survey(True) and m.set_survey(False)
    assert all(r.carbon_density == 1.0 and r.income_factor == 1.0 for r in (m.region, m.region_b, m.region_c, m.region_d))
    assert m.survey["seed"] == 0


def test_a_run_with_the_mode_switched_on_then_off_gives_the_golden_figures(game_env):
    from test_golden_core_numbers import GOLDEN_FIGURES, _figures, _play  # noqa: PLC0415 -- the pinned standard run
    m = game_env.module
    m.set_survey(True)
    m.next_map()
    m.set_survey(False)
    _play(game_env)
    assert _figures(game_env) == GOLDEN_FIGURES


@pytest.mark.parametrize("seed", range(6))
def test_every_map_has_one_lean_one_middling_one_rich_region(game_env, seed):
    m = game_env.module
    assert sorted(m.tier_index(label, seed) for label in "ABC") == [0, 1, 2]


def test_ground_changes_feedback_and_income_by_its_factors(game_env):
    m = game_env.module
    assert m.set_survey(True)
    by_tier = {m.tier_index(label): label for label in "ABC"}
    rich = {"A": m.region, "B": m.region_b, "C": m.region_c}[by_tier[2]]
    lean = {"A": m.region, "B": m.region_b, "C": m.region_c}[by_tier[0]]
    assert (rich.carbon_density, rich.income_factor) == (1.3, 1.25) and (lean.carbon_density, lean.income_factor) == (0.8, 0.9)
    for r in (rich, lean):
        r.temperature = m.MELT_THRESHOLD + 4
    assert abs(rich.feedback_bonus() - 4 * m.FEEDBACK_RATE_PER_DEGREE_OVER * 1.3) < 1e-9
    assert abs(lean.feedback_bonus() - 4 * m.FEEDBACK_RATE_PER_DEGREE_OVER * 0.8) < 1e-9
    rich.capacity["output"] = lean.capacity["output"] = 10
    rich.funds = lean.funds = 0.0
    rich.advance_round()
    lean.advance_round()
    assert abs(rich.funds - 10 * m.OUTPUT_INCOME_PER_UNIT * 1.25) < 1e-9
    assert abs(lean.funds - 10 * m.OUTPUT_INCOME_PER_UNIT * 0.9) < 1e-9


def test_rich_ground_tips_sooner_than_lean_ground_with_the_same_plan(game_env):
    m = game_env.module
    m.set_survey(True)
    labels = {m.tier_index(label): label for label in "ABC"}
    regions = {"A": m.region, "B": m.region_b, "C": m.region_c}
    rich, lean = regions[labels[2]], regions[labels[0]]
    first_critical = {}
    for rnd in range(1, 41):
        game_env.advance_round()
        for name, r in (("rich", rich), ("lean", lean)):
            if r.is_critical() and name not in first_critical:
                first_critical[name] = rnd
    assert first_critical["rich"] < first_critical["lean"]


def test_the_rate_breakdown_and_planner_agree_with_the_real_rate_on_any_ground(game_env):
    m = game_env.module
    m.set_survey(True)
    for r in (m.region, m.region_b, m.region_c):
        r.temperature = 14.0
        b = m.rate_breakdown(r)
        assert abs(b["total"] - r.current_rise_rate()) < 1e-9
        temps, _skipped = m.planner_projection(r, {}, rounds=3)
        real = []
        for _ in range(3):
            r.advance_round()
            real.append(r.temperature)
        assert all(abs(a - b2) < 1e-9 for a, b2 in zip(temps[1:], real))


def test_region_d_mirrors_region_a_so_the_comparison_stays_honest(game_env):
    m = game_env.module
    m.set_survey(True)
    assert (m.region_d.carbon_density, m.region_d.income_factor) == (m.region.carbon_density, m.region.income_factor)
    for _ in range(20):
        game_env.advance_round()
    assert abs(m.region.counterfactual_temperature - m.region_d.temperature) < 1e-9  # D is still A's no-action line


def test_a_survey_costs_funds_reveals_the_ground_and_is_one_off(game_env):
    m = game_env.module
    m.set_survey(True)
    game_env.advance_round()  # the desk card is drawn on render
    html = game_env.elements["station-desk"].innerHTML
    assert "Survey office" in html and html.count("data-action=\"survey:") == 3 and "not the richest" in html
    funds = m.region_b.funds
    _click(game_env, "survey:B")
    assert m.region_b.funds == funds - m.SURVEY_COST and m.survey["revealed"] == ["B"]
    assert m.reveal_text("B") in game_env.elements["station-desk"].innerHTML
    _click(game_env, "survey:B")
    assert m.region_b.funds == funds - m.SURVEY_COST  # not charged twice
    m.region_c.funds = 5
    assert m.can_survey("C") is False and m.survey_region("C") is False


def test_the_hint_is_always_true(game_env):
    m = game_env.module
    m.set_survey(True)
    for _ in range(6):
        label = m.not_richest_hint().split("Region ")[1][0]
        assert m.tier_index(label) != 2
        m.next_map()


def test_toggle_and_map_are_locked_after_round_one(game_env):
    m = game_env.module
    _setup_click(game_env, "survey-toggle")
    assert m.survey["on"] is True and "survey mode" in m.unranked_reasons()
    _setup_click(game_env, "survey-map")
    assert m.survey["seed"] == 1
    game_env.advance_round()
    assert m.set_survey(False) is False and m.next_map() is False and m.survey["on"] is True
    assert "Locked once the first round" in game_env.elements["run-setup-body"].innerHTML


def test_the_save_round_trips_and_old_saves_load(game_env):
    m = game_env.module
    m.set_survey(True)
    m.next_map()
    m.next_map()
    m.survey_region("A")
    state = json.loads(json.dumps(m.get_state()))
    assert state["survey"] == {"on": True, "seed": 2, "revealed": ["A"]} and state["unranked"] is True
    m.set_survey(False)
    assert m.load_state(state) and not m.load_problems
    assert m.survey == {"on": True, "seed": 2, "revealed": ["A"]}
    assert m.region_c.carbon_density == m.tier("C")[2]
    state.pop("survey")
    assert m.load_state(state)
    assert m.survey["on"] is False and m.region_c.carbon_density == 1.0


def test_a_corrupt_survey_block_turns_the_mode_off_and_is_named(game_env):
    m = game_env.module
    for bad in ({"on": True, "seed": 9, "revealed": []}, {"on": True, "seed": 0, "revealed": ["Z"]},
                {"on": True, "seed": 0, "revealed": ["A", "A"]}, "x", {"on": 1}):
        state = json.loads(json.dumps(m.get_state()))
        state["survey"] = bad
        assert m.load_state(state)
        assert m.survey["on"] is False and "survey mode" in m.load_problems and m.region.carbon_density == 1.0


def test_a_ladder_rung_will_not_start_in_survey_mode(game_env):
    m = game_env.module
    m.set_survey(True)
    assert m.start_challenge("first_thaw") is False and "survey mode" in m.start_problem()
