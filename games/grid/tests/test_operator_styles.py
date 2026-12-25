"""R4-PG-5: three operator styles as goal lists (owner decision La1)."""
from .deck_helpers import body, press


def test_goals_are_recorded_whatever_style_is_chosen(game_env):
    m = game_env.module
    for _ in range(3):
        game_env.build("battery")
    assert m.goal_done("engineer", "battery") and m.style_progress("engineer")[1] == 6
    assert "Engineer: 1 of 6" in body(game_env, "styles-panel")


def test_choosing_a_style_only_highlights_numbers(game_env):
    m = game_env.module
    before = game_env.state.funds
    press(game_env, "styles-panel", "style-pick", "campaigner")
    assert m.chosen_style() == "campaigner" and game_env.state.funds == before
    assert "style-highlight" in game_env.elements["emissions-display"].classList
    press(game_env, "styles-panel", "style-pick", "economist")
    assert "style-highlight" not in game_env.elements["emissions-display"].classList
    press(game_env, "styles-panel", "style-pick", "economist")
    assert m.chosen_style() == ""


def test_every_list_has_six_reachable_goals(game_env):
    m = game_env.module
    for style in m.STYLES:
        goals = m.STYLES[style][3]
        assert len(goals) == 6 and len({g[0] for g in goals}) == 6
    state = game_env.state
    state.funds = 10 ** 6
    for t in ("battery", "hydro", "wind", "solar", "nuclear"):
        for _ in range(8):
            state.build_plant(t)
    for _ in range(5):
        state.maintain_plant("solar")
    state.invest_demand_response(), state.invest_demand_response(), state.invest_demand_response()
    state.best_clean_streak, state.best_perfect_streak, state.round_number, state.lifetime_revenue = 10, 4, 20, 3000
    m.after_action()
    assert all(m.style_progress(s) == (6, 6) for s in m.STYLES)
