"""GC-24 storm prep: a named storm is forecast three rounds ahead (track and damage radius from the run's seed), insulation,
servicing and batteries cut what it does, it only cuts one round's output and never destroys a plant. Opt-in, off by default."""
import copy
import json
from pathlib import Path

from .pagefiles import page_text

QUIET = dict(rng=lambda: 1.0, age_rng=lambda: 1.0, weather_rng=lambda: 0.5)
# The run seed in game_env is GRID-BCDFG: round 6 is storm Ada, a coastal gale (wind and solar), radius 3.


def _grid(game_env, wind=4, solar=0, round_number=6, age=5.0):
    s = game_env.state
    s.storm_enabled = True
    s.round_number = round_number
    s.demand = 40
    s.funds = 1000
    s.plant_counts["wind"], s.plant_counts["solar"] = wind, solar
    s.plant_age["wind"] = s.plant_age["solar"] = age
    return s


def test_storms_are_a_pure_function_of_the_seed(game_env):
    from grid_storm import storm_for_round
    s = game_env.state
    assert storm_for_round(s, 5) is None and storm_for_round(s, 7) is None
    assert storm_for_round(s, 6) == {"round": 6, "name": "Ada", "track": "coastal", "radius": 3}
    assert storm_for_round(s, 12) == {"round": 12, "name": "Bram", "track": "ice", "radius": 2}
    assert storm_for_round(s, 6) == storm_for_round(s, 6)


def test_off_by_default_nothing_changes_and_nothing_is_saved(game_env):
    s = game_env.state
    assert s.storm_enabled is False and s.storm_this_round() is None and s.storm_ahead() is None
    data = game_env.module.get_state()
    assert not {"storm_enabled", "storm_insulated_for", "last_storm_message"} & set(data)


def test_the_forecast_appears_three_rounds_ahead_and_not_before(game_env):
    s = _grid(game_env, round_number=2)
    assert s.storm_ahead() is None
    s.round_number = 3
    ahead = s.storm_ahead()
    assert ahead["name"] == "Ada" and ahead["ahead"] == 3 and ahead["round"] == 6
    game_env.module.render()
    text = game_env.elements["storm-text"].innerText
    assert "Storm Ada, a coastal gale, lands in 3 round(s), round 6." in text
    assert "In its path: Wind and Solar" in text and "up to 3 unit(s)" in text


def test_hits_follow_radius_service_and_insulation(game_env):
    s = _grid(game_env, wind=4, solar=1)
    assert s.storm_hits() == {"wind": 3, "solar": 1}
    s.plant_age["wind"] = 0.5  # serviced: one unit fewer
    assert s.storm_hits() == {"wind": 2, "solar": 1}
    s.plant_age["wind"] = 5.0
    s.storm_insulated_for = 6  # insulated: halved, rounded down
    assert s.storm_hits() == {"wind": 1}
    s.storm_insulated_for = 7  # insulated for some other storm: no effect
    assert s.storm_hits() == {"wind": 3, "solar": 1}


def test_the_storm_round_cuts_output_and_costs_repairs_but_destroys_nothing(game_env):
    s = _grid(game_env, wind=4)
    full = s.total_capacity()
    assert s.effective_capacity_for_revenue() == full - 3 * 12
    before = dict(s.plant_counts)
    funds = s.funds
    s.advance_round(**QUIET)
    assert s.plant_counts == before
    bill = 3 * 70 * 0.2  # 20% of a wind plant's base cost per unit hit
    assert bill == 42.0
    assert s.last_storm_message.startswith("Storm Ada hit 3 Wind")
    assert s.funds == funds + 12 * 2 - bill  # 12 units still produced, 2 funds each, minus the repair bill
    assert s.lifetime_disruption_spend == bill
    assert s.effective_capacity_for_revenue() == s.total_capacity()  # the next round is a normal one


def test_batteries_cover_the_lost_output_and_funds_never_go_below_zero(game_env):
    s = _grid(game_env, wind=4)
    s.plant_counts["battery"] = 3  # 45 capacity covers the 36 lost
    assert s.storm_lost_output() == 0.0
    t = _grid(game_env, wind=4)
    t.funds = 0
    t.demand = 1000
    t.plant_counts["wind"] = 1
    t.advance_round(**QUIET)
    assert t.funds >= 0.0


def test_a_storm_that_hits_nothing_says_so(game_env):
    s = _grid(game_env, wind=0)
    s.advance_round(**QUIET)
    assert "passed without hitting a plant" in s.last_storm_message


def test_insulating_costs_funds_once_and_only_inside_the_notice_window(game_env):
    s = _grid(game_env, wind=4, solar=1, round_number=1)
    assert s.can_insulate() is False and s.insulate_for_storm() is False
    s.round_number = 3
    assert s.storm_insulate_cost() == 40 + 10 * 5
    funds = s.funds
    assert s.insulate_for_storm() is True and s.funds == funds - 90
    assert s.storm_insulated_for == 6
    assert s.can_insulate() is False and s.insulate_for_storm() is False
    s.funds = 0
    s.storm_insulated_for = 0
    assert s.can_insulate() is False


def test_storm_state_round_trips_and_bad_values_fall_back(game_env):
    m = game_env.module
    s = _grid(game_env)
    s.storm_insulated_for = 6
    s.last_storm_message = "x"
    data = m.get_state()
    assert data["storm_enabled"] is True and data["storm_insulated_for"] == 6
    s.storm_enabled, s.storm_insulated_for, s.last_storm_message = False, 0, ""
    for _ in range(2):
        m.load_state(copy.deepcopy(data))
        assert (m.state.storm_enabled, m.state.storm_insulated_for, m.state.last_storm_message) == (True, 6, "x")
    bad = copy.deepcopy(data)
    bad.update({"storm_enabled": "on", "storm_insulated_for": "six", "last_storm_message": 9})
    m.load_state(bad)
    assert (m.state.storm_enabled, m.state.storm_insulated_for, m.state.last_storm_message) == (False, 0, "")


def test_the_panel_buttons_work(game_env):
    el = game_env.elements
    m = game_env.module
    m.render()
    assert el["storm-toggle-button"].innerText == "Storm season: OFF"
    assert el["storm-insulate-button"].disabled is True
    el["storm-toggle-button"].dispatch("click", None)
    assert game_env.state.storm_enabled is True and el["storm-toggle-button"].innerText == "Storm season: ON"
    s = game_env.state
    s.round_number = 4
    s.funds = 500
    s.plant_counts["wind"] = 2
    m.render()
    assert el["storm-summary"].innerText == "Storm season: ON (storm forecast)"
    assert el["storm-insulate-button"].disabled is False
    el["storm-insulate-button"].dispatch("click", None)
    assert s.storm_insulated_for == 6 and "insulated" in el["storm-text"].innerText
    assert el["storm-insulate-button"].disabled is True


def test_markup_and_pc_config():
    html = page_text("index.html")
    for id_ in ("storm-panel", "storm-summary", "storm-text", "storm-toggle-button", "storm-insulate-button"):
        assert f'id="{id_}"' in html
    config = json.loads((Path(__file__).resolve().parents[1] / "pc-config.json").read_text(encoding="utf-8"))
    assert any(c["id"] == "pc-storm-panel" and "#storm-panel" in c["members"] for c in config["composites"])
