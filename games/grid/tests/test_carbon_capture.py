"""R4-GR-7: a carbon capture retrofit, with the arguments for and against."""
from .deck_helpers import body, press, quiet_round


def test_capture_cuts_emissions_takes_output_and_costs_a_little(game_env):
    game_env.build("coal")
    state = game_env.state
    press(game_env, "capture-panel", "capture", "coal")
    assert state.ccs_fitted("coal") == 1
    assert state.emissions_this_round() == 20 * 3.0 * 0.2
    assert state.effective_capacity_for_revenue() == 16
    assert state.fossil_share() == 1.0
    quiet_round(state)
    assert state.last_round_recap["upkeep"] == 2
    text = body(game_env, "capture-panel")
    assert "The case for" in text and "The case against" in text


def test_capture_leaves_with_the_plant_and_cannot_outnumber_them(game_env):
    game_env.build("gas")
    state = game_env.state
    assert state.retrofit_capture("gas") is True and state.retrofit_capture("gas") is False
    assert state.retrofit_capture("solar") is False
    state.retire_plant("gas")
    assert state.ccs_units["gas"] == 0 and state.emissions_this_round() == 0


def test_saved_only_when_used_and_bad_values_are_cleaned(game_env):
    m = game_env.module
    assert "ccs_units" not in m.get_state()
    game_env.build("gas")
    m.state.retrofit_capture("gas")
    saved = m.get_state()
    saved["ccs_units"] = {"gas": -3, "coal": "x", "solar": 9}
    m.load_state(saved)
    assert m.state.ccs_units == {"coal": 0, "gas": 0}
