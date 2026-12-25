"""R4-CA-13: every clear shows how many seasons until a replant would have beaten the quick income."""


def test_the_line_shows_before_and_after_a_clear(game_env):
    m = game_env.module
    game_env.tick(50)
    game_env.select(0)
    before = game_env.elements["clear-payback"].innerText
    assert before.startswith("Payback: clearing banks") and "season" in before
    game_env.clear()
    assert m.plots[0].state == m.BARE
    assert game_env.elements["clear-payback"].innerText.startswith("Payback: clearing banks")
    assert m.plots[1].state == m.PRESERVED and m.total_income > 0


def test_the_season_count_matches_a_real_replant(game_env):
    m = game_env.module
    m.plots[0].ticks_intact, m.plots[0].value = 60, 150.0
    seasons = m.payback_seasons(m.plots[0])
    clone = m.Plot(0)
    clone.clear_count = 1
    clone.state = m.BARE
    clone.replant()
    ticks = 0
    while clone.value <= 150.0:
        clone.accrue_tick()
        clone.advance_recovery()
        ticks += 1
    assert seasons == max(1, -(-ticks // m.SEASON_CYCLE_TICKS))


def test_a_fresh_or_replanting_plot_says_nothing(game_env):
    game_env.select(0)
    assert game_env.elements["clear-payback"].innerText == ""
