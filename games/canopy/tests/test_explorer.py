"""R4-PC-15: ten achievements for trying every kind of action, season and plot state."""


def test_actions_and_states_are_noticed(game_env):
    m = game_env.module
    game_env.select(0)
    game_env.clear()
    game_env.replant()
    assert m.tend_plot(1) is True
    assert "explorer_hands" in m.achievement_ids_earned()
    game_env.tick(1)
    assert {"preserved", "replanting"} <= m.explored("state")
    assert "explorer_complete" not in m.achievement_ids_earned()


def test_all_four_seasons(game_env):
    m = game_env.module
    game_env.tick(m.SEASON_CYCLE_TICKS * 4 + 1)
    assert "explorer_seasons" in m.achievement_ids_earned()


def test_the_explorer_needs_the_other_nine(game_env):
    m = game_env.module
    assert len(m.EXPLORER_IDS) == 9
    m.achievement_ledger.update(m.EXPLORER_IDS)
    assert "explorer_complete" in m.achievement_ids_earned()
