"""GI-24: Seasons. Opt-in; four fixed seasons of three rounds that nudge income and arrivals a little and are shown ahead
of time. Off by default, so a region that never switches it on plays and saves exactly as before."""
import json

from systems_helpers import click_act, click_elsewhere

from drift_rules import SEASON_LENGTH, SEASONS, season_for_round  # noqa: E402  (the game folder is on sys.path)


def test_the_rounds_cycle_spring_summer_harvest_winter_three_rounds_each():
    labels = [season_for_round(r)["label"] for r in range(1, 14)]
    assert SEASON_LENGTH == 3
    assert labels == ["Spring"] * 3 + ["Summer"] * 3 + ["Harvest"] * 3 + ["Winter"] * 3 + ["Spring"]
    assert [s["id"] for s in SEASONS] == ["spring", "summer", "autumn", "winter"]


def test_seasons_are_off_by_default_and_change_no_number(game_env):
    region = game_env.region
    assert region.seasons_enabled is False and region.season() is None
    assert region.arrivals_this_round() == 5.0
    game_env.advance_round()
    assert region.funds == 350.0  # the base income, no season modifier
    assert game_env.elements["season-display"].hidden is True


def test_a_winter_round_brings_more_arrivals_and_less_income(game_env):
    region = game_env.region
    region.seasons_enabled = True
    region.round_number = 10  # first winter round
    assert region.season()["id"] == "winter"
    assert region.arrivals_this_round() == 5.0 * 1.10 + region.background_severity * 3.0 * 1.10
    funds = region.funds
    region.advance_round()
    assert round(region.funds - funds, 6) == round(50.0 * 0.95, 6)


def test_the_harvest_pays_more_income(game_env):
    region = game_env.region
    region.seasons_enabled = True
    region.round_number = 7
    funds = region.funds
    region.advance_round()
    assert round(region.funds - funds, 6) == round(50.0 * 1.15, 6)


def test_the_forecast_uses_each_rounds_season(game_env):
    region = game_env.region
    off = game_env.module.forecast_arrivals(region)
    region.seasons_enabled = True
    on = game_env.module.forecast_arrivals(region)
    # rounds 1-3 are spring (+5%); the 5-round horizon covers rounds 1 to 5, so the first three are 5% up
    assert on[0] == off[0] * 1.05 and on[2] == off[2] * 1.05
    assert on[3] == off[3]  # summer: income only
    assert "season" in game_env.module.forecast_message(region)


def test_the_season_line_names_the_season_and_what_comes_next(game_env):
    game_env.region.seasons_enabled = True
    game_env.module.render()
    el = game_env.elements["season-display"]
    assert el.hidden is False
    assert "Spring" in el.innerText and "3 rounds left" in el.innerText and "Next: " in el.innerText and "Summer" in el.innerText
    assert game_env.elements["region-visual"].dataset.season == "spring"
    game_env.region.round_number = 3
    game_env.module.render()
    assert "1 round left" in game_env.elements["season-display"].innerText


def test_the_toggle_button_switches_seasons_on_and_off(game_env):
    html = game_env.elements["extras-body"].innerHTML
    assert 'data-act="toggle:seasons"' in html and "Seasons: OFF" in html
    click_act(game_env, "extras-body", "toggle:seasons")
    assert game_env.region.seasons_enabled is True
    assert "Seasons: ON" in game_env.elements["extras-body"].innerHTML
    click_elsewhere(game_env, "extras-body")  # a click that is not on a button changes nothing
    assert game_env.region.seasons_enabled is True
    click_act(game_env, "extras-body", "toggle:seasons")
    assert game_env.region.seasons_enabled is False
    assert game_env.elements["region-visual"].dataset.season == ""


def test_the_passive_region_meets_the_same_seasons(game_env):
    region = game_env.region
    region.seasons_enabled = True
    for _ in range(9):
        game_env.advance_round()
    plain = game_env.module._simulate_control_region(10, False, False, False)
    seasonal = game_env.module._simulate_control_region(10, False, False, True)
    assert seasonal.total_arrivals != plain.total_arrivals


def test_seasons_ride_the_save_only_when_on(game_env):
    state = game_env.module.get_state()
    assert "systems" not in state
    game_env.region.seasons_enabled = True
    state = json.loads(json.dumps(game_env.module.get_state()))
    assert state["systems"] == {"seasons": True}
    game_env.region.seasons_enabled = False
    assert game_env.module.load_state(state) is True
    assert game_env.region.seasons_enabled is True
    game_env.module.load_state({"round_number": 2})  # an old save without the key
    assert game_env.region.seasons_enabled is False
    game_env.module.load_state({"systems": "junk"})
    assert game_env.region.seasons_enabled is False
    game_env.module.load_state({"systems": {"seasons": "yes"}})
    assert game_env.region.seasons_enabled is False
