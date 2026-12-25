"""R4-GR-14: the fleet age timeline."""
from .deck_helpers import body


def test_it_shows_when_each_fleet_risks_and_wears_out(game_env):
    m = game_env.module
    state = game_env.state
    state.plant_counts.update({"coal": 2, "gas": 1, "wind": 1})
    state.plant_age.update({"coal": 14.0, "gas": 12.0, "wind": 0.0})
    rows = {r["plant"]: r for r in m.fleet_timeline(state)}
    assert rows["coal"]["risk_in"] == 0 and rows["coal"]["worn_in"] == 10
    assert rows["wind"]["risk_in"] == 9 and rows["wind"]["cells"][0] == 0
    assert "Coal and Gas" in m.cliff_warning(list(rows.values()))
    m.render()
    assert "Retirement cliff" in body(game_env, "timeline-panel")


def test_an_empty_grid_says_so(game_env):
    game_env.module.render()
    assert "Nothing is standing" in body(game_env, "timeline-panel")
