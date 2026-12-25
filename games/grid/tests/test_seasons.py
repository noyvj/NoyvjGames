"""R4-GR-4: the winter and summer split."""
import json
from pathlib import Path

from .deck_helpers import body, press, quiet_round

GAME_DIR = Path(__file__).resolve().parent.parent
DATA = json.loads((GAME_DIR / "data" / "seasonal_factors.json").read_text(encoding="utf-8"))


def test_the_factors_match_the_dated_eia_file(game_env):
    m = game_env.module
    assert DATA["read"] and DATA["source"]["monthly_url"].startswith("https://www.eia.gov/")
    assert set(DATA["types"]) == set(m.SEASON_FACTORS) == set(m.GENERATION_TYPES)
    for kind, row in DATA["types"].items():
        assert m.SEASON_FACTORS[kind] == (row["summer_factor"], row["winter_factor"]), kind


def test_off_by_default_and_nothing_extra_is_saved(game_env):
    state = game_env.module.state
    assert state.seasons_on is False
    quiet_round(state)
    saved = game_env.module.get_state()
    assert not {"seasons_on", "seasons_met", "season_last"} & set(saved)


def test_it_is_chosen_before_the_run_starts(game_env):
    m = game_env.module
    m.render()
    press(game_env, "seasons-panel", "seasons-toggle")
    assert m.state.seasons_on
    assert "Summer peak" in body(game_env, "seasons-panel")
    game_env.build("coal")
    assert not m.set_seasons(m.state, False) and m.state.seasons_on


def test_one_solar_fleet_meets_summer_but_not_winter(game_env):
    m = game_env.module
    state = m.state
    m.set_seasons(state, True)
    state.plant_counts["solar"] = 10  # 100 all year: 132 in summer, 68 in winter
    result = m.season_result(state, state.total_capacity(), 100, 1)
    assert result["summer"][0] > result["summer"][1] and result["winter"][0] < result["winter"][1]
    state.plant_counts["wind"] = 6  # a mix covers both
    assert m.both_met(m.season_result(state, state.total_capacity(), 100, 1))


def test_batteries_need_sun_or_wind(game_env):
    m = game_env.module
    state = m.state
    state.plant_counts["battery"] = 2
    assert m.season_supply(state, 0.0) == (0.0, 0.0)


def test_sales_follow_the_peaks_and_the_round_is_counted(game_env):
    m = game_env.module
    plain, seasonal = m.GridState(), m.GridState()
    m.set_seasons(seasonal, True)
    for state in (plain, seasonal):
        state.plant_counts["solar"] = 10
        quiet_round(state)
    assert seasonal.last_round_recap["base_revenue"] < plain.last_round_recap["base_revenue"]
    assert seasonal.season_last and seasonal.seasons_met == 0
    mixed = m.GridState()
    m.set_seasons(mixed, True)
    mixed.plant_counts.update({"coal": 4, "wind": 5})
    quiet_round(mixed)
    assert mixed.seasons_met == 1


def test_a_seasons_run_saves_and_loads(game_env):
    m = game_env.module
    m.set_seasons(m.state, True)
    m.state.plant_counts["coal"] = 8
    quiet_round(m.state)
    saved = m.get_state()
    m.state = m.GridState()
    m.load_state(saved)
    assert m.state.seasons_on and m.state.seasons_met == 1 and m.state.season_last["winter"][0] > 0
    assert m.make_code(m.state)[0] is None
