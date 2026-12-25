"""R4-PN goals and records (champ_mine_goals.py) and the "Made for you" panel they share."""


def test_three_standing_goals_show_above_the_farm(game_env):
    module = game_env.module
    goals = module.standing_goals()
    assert [label for label, _d, _t in goals] == ["Week 1 plots to Blooming", "200 practice points", "10 plots Automated"]
    strip = game_env.elements["mine-strip"]
    assert strip.hidden is False
    assert "Week 1 plots to Blooming" in " ".join(e.innerText for e in strip.descendants())


def test_a_met_goal_moves_on_to_the_next(game_env):
    module, state = game_env.module, game_env.state
    for plot in state.plots[:10]:
        plot.stage = "automated"
    assert module.standing_goals()[2] == ("20 plots Automated", 10, 20)
    for plot in state.row_plots(1):
        plot.stage = "blooming"
    assert module.standing_goals()[0][0] == "Week 2 plots to Blooming"


def test_the_panel_lists_tools_and_an_old_save_loads_clean(game_env):
    module = game_env.module
    module.toggle_extra("mine")
    module.render()
    assert game_env.elements["mine-panel"].hidden is False
    assert "mine" not in module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert module.mine_state() == {}
