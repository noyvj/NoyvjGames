"""R4-PI-2: rescue boats."""


def click(env, action, arg=""):
    handled, sentence = env.module.handle_harbour(action, arg)
    env.module.render()
    return handled, sentence


def storm(env):
    env.state.set_storm_mode(True)
    env.state.season = 5
    env.module.render()


def test_calls_are_fixed_by_the_season_and_one_to_three(game_env):
    calls = game_env.module.calls_for
    assert calls(5) == calls(5)
    assert {len(calls(s)) for s in range(1, 40)} == {1, 2, 3}
    assert len({b["name"] for s in range(5, 200, 5) for b in calls(s)}) == len(game_env.module.RESCUE_BOATS)


def test_no_calls_outside_a_storm_season_and_no_number_changes(game_env):
    assert click(game_env, "rescue:open", "0.s")[1] == "No boats are calling."
    storm(game_env)
    before = (game_env.state.funds, game_env.state.acidity, game_env.state.season)
    boat = game_env.module.calls_for(5)[0]
    wrong = "n" if game_env.module.right_gate(boat) == "s" else "s"
    assert "waits in sheltered water" in click(game_env, "rescue:open", f"0.{wrong}")[1]
    assert (game_env.state.funds, game_env.state.acidity, game_env.state.season) == before
    click(game_env, "rescue:restore")
    assert "rescue" not in game_env.state.harbour
    assert "safe inside" in click(game_env, "rescue:open", f"0.{game_env.module.right_gate(boat)}")[1]
    assert boat["name"] in game_env.module.keep_ids("boats")


def test_picks_save_and_old_or_bad_saves_load(game_env):
    m = game_env.module
    storm(game_env)
    click(game_env, "rescue:open", "0.s")
    data = m.get_state()
    assert data["harbour"]["rescue"] == {"season": 5, "picks": {"0": "s"}}
    m.load_state({k: v for k, v in data.items() if k != "harbour"})
    assert game_env.state.harbour == {}
    m.load_state({**data, "harbour": {"rescue": {"season": "x", "picks": {"0": "q"}}}})
    assert game_env.state.harbour == {}
