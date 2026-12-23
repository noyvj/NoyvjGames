"""G-6: three named difficulty presets (Gentle / Standard / Severe) chosen before round 1."""

import json


class _Target:
    """A click target for the delegated Run setup handler: closest() answers with a button carrying data-action."""

    def __init__(self, action):
        self._action = action

    def closest(self, _selector):
        return self

    def getAttribute(self, _name):
        return self._action


class _Event:
    def __init__(self, action):
        self.target = _Target(action)


def _click(env, action):
    env.elements["run-setup-body"].dispatch("click", _Event(action))


def test_standard_by_default_and_nothing_changes(game_env):
    m = game_env.module
    assert m.difficulty == "standard"
    assert game_env.region.funds == m.STARTING_FUNDS
    assert game_env.region.current_rise_rate() == m.BASE_TEMP_RISE_PER_ROUND
    assert m.invest_cost("monitor") == m.INVEST_COST["monitor"]
    assert "difficulty" not in m.get_state()
    assert m.unranked_reasons() == []


def test_gentle_and_severe_change_all_four_numbers(game_env):
    m = game_env.module
    assert m.set_difficulty("gentle")
    assert game_env.region.funds == m.STARTING_FUNDS + 100
    assert m.region_d.funds == m.STARTING_FUNDS + 100
    assert abs(game_env.region.current_rise_rate() - 0.8) < 1e-9
    assert m.invest_cost("monitor") == 15
    game_env.region.temperature = m.MELT_THRESHOLD + 4
    expected = 4 * m.FEEDBACK_RATE_PER_DEGREE_OVER * 0.75
    assert abs(game_env.region.feedback_bonus() - expected) < 1e-9
    assert m.set_difficulty("severe")
    assert game_env.region.funds == m.STARTING_FUNDS - 60
    assert m.invest_cost("monitor") == 25
    assert abs(m.base_rise_per_round(1) - 1.2) < 1e-9


def test_switching_before_round_one_is_exact_both_ways(game_env):
    m = game_env.module
    m.set_difficulty("severe")
    m.set_difficulty("gentle")
    m.set_difficulty("standard")
    assert game_env.region.funds == m.STARTING_FUNDS


def test_locked_after_the_first_round(game_env):
    m = game_env.module
    game_env.advance_round()
    assert m.can_set_difficulty() is False
    assert m.set_difficulty("severe") is False
    assert m.difficulty == "standard"


def test_unknown_key_is_refused(game_env):
    assert game_env.module.set_difficulty("brutal") is False


def test_monitor_investment_charges_the_preset_price(game_env):
    m = game_env.module
    m.set_difficulty("gentle")
    before = game_env.region.funds
    game_env.invest("monitor")
    assert before - game_env.region.funds == 15
    assert "(15)" in game_env.elements["monitor-invest-button"].innerText


def test_a_non_standard_run_is_unranked_and_says_why(game_env):
    m = game_env.module
    m.set_difficulty("severe")
    assert m.unranked_reasons() == ["a custom difficulty"]
    assert m.get_state()["unranked"] is True
    assert "custom difficulty" in m.unranked_note()


def test_save_round_trip_and_old_saves(game_env):
    m = game_env.module
    m.set_difficulty("gentle")
    game_env.advance_round()
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["difficulty"] == "gentle"
    m.runstate.difficulty = "standard"
    assert m.load_state(saved)
    assert m.difficulty == "gentle"
    old = json.loads(json.dumps(saved))
    del old["difficulty"]
    m.load_state(old)
    assert m.difficulty == "standard"


def test_a_bad_saved_difficulty_falls_back_and_is_named(game_env):
    m = game_env.module
    saved = json.loads(json.dumps(m.get_state()))
    saved["difficulty"] = "impossible"
    m.load_state(saved)
    assert m.difficulty == "standard"
    assert "difficulty" in m.load_problems


def test_undo_keeps_the_difficulty(game_env):
    m = game_env.module
    m.set_difficulty("severe")
    game_env.advance_round()
    m.region.funds += 500
    assert m.undo_last_round()
    assert m.difficulty == "severe"


def test_stewards_are_scored_on_standard_whatever_is_chosen(game_env):
    m = game_env.module
    standard = m.simulate_steward("kai")
    m.set_difficulty("severe")
    assert m.simulate_steward("kai") == standard
    assert m.difficulty == "severe"


def test_the_panel_lists_three_buttons_and_the_chosen_one_is_pressed(game_env):
    html = game_env.elements["run-setup-body"].innerHTML
    for key in ("gentle", "standard", "severe"):
        assert f'data-action="difficulty:{key}"' in html
    assert 'id="setup-difficulty-standard" class="secondary" data-action="difficulty:standard" aria-pressed="true"' in html


def test_clicking_a_button_chooses_it_and_redraws(game_env):
    _click(game_env, "difficulty:severe")
    m = game_env.module
    assert m.difficulty == "severe"
    html = game_env.elements["run-setup-body"].innerHTML
    assert 'data-action="difficulty:severe" aria-pressed="true"' in html
    assert "unranked" in html


def test_the_panel_is_not_rewritten_when_nothing_changed(game_env):
    m = game_env.module
    el = game_env.elements["run-setup-body"]
    first = el.innerHTML
    el.innerHTML = "marker"
    m.render()
    assert el.innerHTML == "marker"  # unchanged markup is not written again, so focus is kept
    el.innerHTML = first
