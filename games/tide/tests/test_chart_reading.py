"""R4-PI-24: chart-reading puzzles."""


def click(env, action, arg=""):
    handled, sentence = env.module.handle_harbour(action, arg)
    env.module.render()
    return handled, sentence


def test_every_chart_has_exactly_one_answer_and_needs_the_sounding(game_env):
    m = game_env.module
    assert len(m.CHARTS) == 8
    for chart in m.CHARTS:
        assert len(chart[6]) == 36 and m.fits(chart) == [chart[3]]
        by_bearing = [s for s in range(36) if s not in (chart[1][1], chart[2][1])
                      and m.agrees(m.bearing(chart[1][1], s), chart[4]) and m.agrees(m.bearing(chart[2][1], s), chart[5])]
        assert len(by_bearing) > 1


def test_bearings_read_north_up(game_env):
    bearing = game_env.module.bearing
    assert [bearing(14, s) for s in (8, 15, 20, 13)] == [0, 90, 180, 270]


def test_wrong_pick_retries_and_a_neighbour_counts(game_env):
    m = game_env.module
    click(game_env, "charts:chart", "0")
    assert click(game_env, "charts:check")[1] == ""
    click(game_env, "charts:pick", "35")
    assert "Try again" in click(game_env, "charts:check")[1]
    assert m.keep_ids("charts") == []
    click(game_env, "charts:pick", str(m.CHARTS[0][3] + 1))
    assert click(game_env, "charts:check")[1].startswith("Close enough")
    assert m.keep_ids("charts") == ["0"]


def test_every_chart_solves_and_bad_clicks_do_nothing(game_env):
    m = game_env.module
    for i, chart in enumerate(m.CHARTS):
        click(game_env, "charts:chart", str(i))
        click(game_env, "charts:pick", str(chart[1][1]))  # a landmark cannot be picked
        assert click(game_env, "charts:check")[1] == ""
        click(game_env, "charts:pick", str(chart[3]))
        assert click(game_env, "charts:check")[1].startswith("Exactly")
    assert len(m.keep_ids("charts")) == 8
