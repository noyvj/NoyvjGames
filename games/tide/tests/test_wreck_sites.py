"""R4-PI-22: wreck sites."""


def click(env, action, arg=""):
    handled, sentence = env.module.handle_harbour(action, arg)
    env.module.render()
    return handled, sentence


def test_six_sites_on_distinct_squares_with_three_things_each(game_env):
    wrecks = game_env.module.WRECKS
    assert len(wrecks) == 6 and len({w[1] for w in wrecks}) == 6 and len({w[0] for w in wrecks}) == 6
    assert all(len(w[4]) == 3 and 0 <= w[1] < 20 for w in wrecks)
    assert game_env.module.ITEM_COUNT == 18


def test_one_survey_a_season_and_a_distance_clue(game_env):
    m = game_env.module
    assert "nearest wreck is 1 square away" in click(game_env, "wreck:survey", "3")[1]
    assert click(game_env, "wreck:survey", "9")[1] == ""  # spent this season
    game_env.state.season += 1
    assert click(game_env, "wreck:survey", "9")[1] == "A wreck: The Long Lamp."
    assert m.keep_ids("wrecks") == ["lamp"]


def test_salvage_only_from_found_wrecks(game_env):
    m = game_env.module
    click(game_env, "wreck:lift", "lamp.key")
    assert m.keep_ids("salvage") == []
    click(game_env, "wreck:survey", "9")
    assert click(game_env, "wreck:lift", "lamp.key")[1].startswith("Up comes")
    click(game_env, "wreck:lift", "lamp.key")
    click(game_env, "wreck:lift", "lamp.nothing")
    assert m.keep_ids("salvage") == ["lamp.key"]


def test_survey_saves_and_old_or_bad_saves_load(game_env):
    m = game_env.module
    click(game_env, "wreck:survey", "0")
    data = m.get_state()
    assert data["harbour"]["wreck"] == {"season": 1, "tiles": [0]}
    m.load_state({k: v for k, v in data.items() if k not in ("harbour", "keep")})
    assert game_env.state.harbour == {}
    m.load_state({**data, "harbour": {"wreck": {"season": 1, "tiles": [999, "x"]}}})
    assert game_env.state.harbour == {}


def test_every_site_can_be_found(game_env):
    for wreck in game_env.module.WRECKS:
        click(game_env, "wreck:survey", str(wreck[1]))
        game_env.state.season += 1
    assert len(game_env.module.keep_ids("wrecks")) == 6
