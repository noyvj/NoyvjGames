"""R4-PC-7: forest fog is an opt-in switch that only changes what the grid shows."""

import json

PREF = "canopy-forest-fog"


def _misty(env, index):
    return "plot-fog" in env.elements[f"plot-{index}"].className


def test_it_is_off_by_default(game_env):
    m = game_env.module
    assert not any(_misty(game_env, i) for i in range(36))
    game_env.select(0)
    game_env.tick(1)
    m.tend_plot(0)
    assert "fog_explored" not in m.get_state()


def test_unexplored_plots_are_hidden_except_the_camp_and_tending_clears_neighbours(game_env):
    m = game_env.module
    game_env.set_pref(PREF, "true")
    m.render()
    assert _misty(game_env, 0) and not any(_misty(game_env, i) for i in (14, 15, 20, 21))
    tile = game_env.elements["plot-0"]
    assert "hidden in mist" in tile.getAttribute("aria-label") and tile.innerText == ""
    assert "value" not in tile.getAttribute("aria-label")
    game_env.tick(1)
    assert m.tend_plot(1)
    assert not any(_misty(game_env, i) for i in (0, 1, 2, 7)) and _misty(game_env, 3)


def test_every_action_still_works_in_the_mist(game_env):
    m = game_env.module
    game_env.set_pref(PREF, "true")
    m.render()
    game_env.tick(5)
    game_env.select(0)
    assert "hidden in mist" in game_env.elements["selected-plot-state"].innerText
    assert not game_env.elements["clear-button"].disabled
    game_env.clear()
    assert m.plots[0].state == m.BARE and m.total_income > 0 and not _misty(game_env, 0)
    game_env.select(5)
    assert m.tend_plot(5)


def test_the_explored_plots_are_saved_and_an_old_save_loads(game_env):
    m = game_env.module
    old = json.loads(json.dumps(m.get_state()))
    game_env.set_pref(PREF, "true")
    game_env.tick(1)
    m.tend_plot(1)
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["fog_explored"] == [0, 1, 2, 7]
    m.reset_session()
    assert not m.fog_explored and _misty(game_env, 0)
    m.load_state(saved)
    assert not _misty(game_env, 0) and _misty(game_env, 3)
    m.load_state(old)
    assert not m.fog_explored and _misty(game_env, 0)
    m.load_state({**saved, "fog_explored": [3, "x", None, 999, True]})
    assert m.fog_explored == {3}
