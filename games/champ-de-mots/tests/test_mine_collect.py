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
