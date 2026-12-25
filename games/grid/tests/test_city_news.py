"""R4-GR-2: big new demand is announced a few rounds ahead."""


def press(game_env, panel_id, action, arg=""):
    """A click on a data-action button inside a deck panel."""

    class Target:
        def getAttribute(self, name):
            return {"data-action": action, "data-arg": arg}.get(name)

    class Event:
        type = "click"
        target = Target()

    game_env.elements[panel_id].dispatch("click", Event())


def test_off_by_default_and_saves_nothing_new(game_env):
    m = game_env.module
    assert game_env.state.news_from == 0 and "news_from" not in m.get_state()
    assert m.news_upcoming(game_env.state) == []


def test_each_project_is_announced_three_rounds_ahead_then_arrives(game_env):
    m = game_env.module
    press(game_env, "news-panel", "news-toggle")
    state = game_env.state
    assert state.news_from == 1
    seen = {}
    for _ in range(14):
        for away, _title, demand in m.news_upcoming(state):
            seen.setdefault(state.round_number + away, (away, demand))
        before = state.demand
        state.advance_round(rng=lambda: 1.0, age_rng=lambda: 1.0)
        growth = state.demand - before
        expected = seen.get(state.round_number)
        assert growth == 10 + (expected[1] if expected else 0)
    assert [r for r in seen] == [7, 14] and all(v[0] == 3 for v in seen.values())
    assert m.get_state()["news_from"] == 1
    assert "City news" not in game_env.elements["deck-notices"].innerHTML or m.news_upcoming(state)


def test_switching_on_late_never_springs_a_surprise(game_env):
    m = game_env.module
    state = game_env.state
    for _ in range(5):
        state.advance_round(rng=lambda: 1.0, age_rng=lambda: 1.0)
    press(game_env, "news-panel", "news-toggle")
    assert m.news_event(state, 7) is None and m.news_event(state, 14) is not None
