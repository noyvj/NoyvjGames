"""R4-CA-10: the tree-age view tints and prints each standing plot's age."""


def _marks(game_env, index):
    return [c for c in game_env.elements[f"plot-{index}"].children if str(c.className).startswith("age-mark")]


def test_off_by_default_and_prints_the_age_when_on(game_env):
    m = game_env.module
    game_env.tick(1)
    assert _marks(game_env, 0) == []
    m.plots[1].ticks_intact = 125
    m.set_age_overlay(True)
    assert _marks(game_env, 0)[0].innerText == "0s" and "age-mark--0" in _marks(game_env, 0)[0].className
    assert _marks(game_env, 1)[0].innerText == "3s" and "age-mark--2" in _marks(game_env, 1)[0].className
    assert "3 seasons" in game_env.elements["plot-1"].getAttribute("aria-label")
    game_env.select(0)
    game_env.clear()
    assert _marks(game_env, 0) == []
    m.set_age_overlay(False)
    assert _marks(game_env, 1) == [] and m.age_overlay_on() is False
