"""R4-PN collections (champ_mine_collect.py)."""


def _panel_text(env):
    return " ".join(e.innerText for e in env.elements["mine-panel"].descendants())


def _open(env, key):
    env.module.show_tool(key)
    env.module.render()


def test_greenhouse_shows_one_plant_per_automated_plot(game_env):
    module, state = game_env.module, game_env.state
    _open(game_env, "greenhouse")
    assert "Plants on the shelves: 0 of" in _panel_text(game_env)
    for plot in state.row_plots(1)[:3]:
        plot.stage = "automated"
    module.render()
    assert "Plants on the shelves: 3 of" in _panel_text(game_env)
    plot = state.row_plots(1)[0]
    plant = game_env.elements[f"greenhouse-plant-{plot.plot_id}"]
    assert "<polygon" in plant.innerHTML and plot.label in plant.getAttribute("aria-label")
    plant.dispatch("click")
    assert plot.label in game_env.elements["greenhouse-tag"].innerText


def test_a_beaten_stubborn_word_goes_into_a_jar_and_stays(game_env):
    module, state = game_env.module, game_env.state
    plot = state.plots[0]
    plot.fail_run = 4
    state.review(plot.plot_id, False)
    assert module.jars == {"stubborn": [plot.plot_id], "jarred": []}
    plot.fail_run = 0
    for _ in range(3):
        state.advance_day(5)
        state.review(plot.plot_id, True)
    assert module.jars["jarred"] == [plot.plot_id]
    _open(game_env, "jars")
    assert "Jars on the shelf: 1." in _panel_text(game_env)
    saved = module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert module.jars == {"stubborn": [], "jarred": []}
    module.load_state(saved)
    assert module.jars["jarred"] == [plot.plot_id]


def test_rule_cards_are_handed_over_as_weeks_open(game_env):
    module, state = game_env.module, game_env.state
    first = module.handed_cards()
    assert first and {p.sequence for p in first} == {state.plots[0].sequence}
    module.render()
    assert "card-read-button" in game_env.elements
    game_env.elements["card-read-button"].dispatch("click")
    assert module.cards["seen"] == [first[0].plot_id] and "mine-card" in game_env.elements
    module.take_all_cards()
    assert module.new_cards() == []
    state.review(next(p for p in state.plots if p.sequence == 3).plot_id, True)
    assert module.new_cards() and {p.sequence for p in module.new_cards()} == {3}
    module.take_all_cards()
    saved = module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert [p.plot_id for p in module.new_cards()] == [p.plot_id for p in first]
    module.load_state(saved)
    assert module.new_cards() == []
