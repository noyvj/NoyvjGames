"""R4-CA-12: planting in the right season establishes faster, and the season strip says when."""


def _replant(game_env, index):
    game_env.select(index)
    game_env.clear()
    game_env.replant()
    return game_env.module.plots[index].replant_ticks_remaining


def test_in_season_planting_is_quicker(game_env):
    m = game_env.module
    spring = _replant(game_env, 0)
    m.runstate.forest_tick = 2 * m.SEASON_CYCLE_TICKS  # autumn: the standard seedling's season
    autumn = _replant(game_env, 14)
    assert autumn < spring == m.RECOVERY_TICKS


def test_the_strip_hints_at_the_best_moment(game_env):
    m = game_env.module
    m.render()
    hint = game_env.elements["planting-hint"]
    assert "Autumn" in hint.innerText and f"in {2 * m.SEASON_CYCLE_TICKS} ticks" in hint.innerText
    m.runstate.forest_tick = 2 * m.SEASON_CYCLE_TICKS
    m.render()
    assert hint.innerText.startswith("Good moment") and "planting-hint--now" in hint.className
