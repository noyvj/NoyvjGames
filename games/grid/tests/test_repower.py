"""R4-GR-6: convert an old coal plant into a gas or biomass plant for a fee."""
from .deck_helpers import press, quiet_round


def test_coal_to_gas(game_env):
    game_env.build("coal")
    state = game_env.state
    funds = state.funds
    press(game_env, "repower-panel", "repower", "gas")
    assert (state.plant_counts["coal"], state.plant_counts["gas"]) == (0, 1)
    assert state.funds == funds - 30 and len(state.plant_names["gas"]) == 1


def test_coal_to_biomass_adds_capacity_pays_fuel_and_is_not_fossil(game_env):
    game_env.build("coal")
    state = game_env.state
    press(game_env, "repower-panel", "repower", "biomass")
    assert state.total_capacity() == 20 and state.fossil_share() == 0.0 and state.emissions_this_round() == 15
    funds = state.funds
    quiet_round(state)
    assert state.funds == funds + 20 * 2 - 2 and state.last_round_recap["upkeep"] == 2
    press(game_env, "repower-panel", "retire-biomass")
    assert state.biomass_units == 0


def test_no_coal_no_funds_no_work_and_old_saves_unchanged(game_env):
    m = game_env.module
    state = game_env.state
    assert state.repower_coal("gas") is False and "biomass_units" not in m.get_state()
    state.plant_counts["coal"] = 1
    state.funds = 10
    assert state.repower_coal("biomass") is False
    state.funds = 100
    state.repower_coal("biomass")
    saved = m.get_state()
    m.load_state(saved)
    assert m.state.biomass_units == 1
    saved.pop("biomass_units")
    m.load_state(saved)
    assert m.state.biomass_units == 0
