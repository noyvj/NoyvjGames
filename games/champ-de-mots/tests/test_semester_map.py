"""CHMG-32 Semester Map: minigame marks per week, the practised-least list and watering a week from its town."""


def test_a_minigame_answer_lights_its_week_but_review_does_not(game_env):
    module, state = game_env.module, game_env.state
    plot = state.plots[0]
    module.credit_review_plot(plot, "review")
    assert module.week_play == {}
    module.credit_game_plot(plot, "pairs")
    module.credit_game_plot(plot, "blitz")
    town = module.towns()[0]
    assert (town["seq"], town["games"], town["plays"]) == (plot.sequence, 2, 2)


def test_one_town_per_week_and_the_least_practised_come_first(game_env):
    module = game_env.module
    assert len(module.towns()) == len({plot.sequence for plot in game_env.state.plots})
    module.note_week_play(1, "pairs")
    assert [t["seq"] for t in module.least_practised()] == [2, 3, 4]


def test_watering_a_town_starts_that_week(game_env):
    module = game_env.module
    game_env.elements["semmap-toggle-button"].dispatch("click", None)
    assert game_env.elements["semmap-panel"].hidden is False
    module.open_town(2)
    module.water_town(2)
    assert game_env.elements["semmap-toggle-button"].innerText.endswith("Semester Map")
    assert module.review_queue and all(game_env.state.plots_by_id[pid].sequence == 2 for pid in module.review_queue)
