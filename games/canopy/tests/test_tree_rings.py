"""R4-CA-11: a mature plot's rings, one per season, with a notch for each clearing next door."""


def test_a_young_plot_shows_no_rings_and_a_mature_one_does(game_env):
    m = game_env.module
    game_env.select(0)
    assert game_env.elements["tree-rings"].innerHTML == ""
    m.plots[0].ticks_intact = 130
    game_env.select(0)
    assert "3 rings" in game_env.elements["tree-rings"].innerHTML and "no notches" in game_env.elements["tree-rings"].innerHTML


def test_clearing_next_door_notches_and_undo_takes_it_back(game_env):
    m = game_env.module
    m.plots[0].ticks_intact = 130
    game_env.select(1)
    game_env.clear()
    assert m.plots[0].scars == [3] and m.plots[2].scars == [0] and m.plots[14].scars == []
    game_env.select(0)
    assert "1 notch from" in game_env.elements["tree-rings"].innerHTML
    game_env.select(1)
    assert m.undo_last_clear() is True and m.plots[0].scars == []


def test_a_projection_copy_leaves_no_notches_and_scars_are_saved(game_env):
    m = game_env.module
    m.pending_stakeholder_request = {"plot_index": 1, "reason": "housing", "kind": "clear"}
    m.request_projection_text()
    assert m.plots[0].scars == []
    m.plots[0].scars = [2, 5]
    state = m.get_state()
    m.reset_session()
    m.load_state(state)
    assert m.plots[0].scars == [2, 5]
    state["plots"][0]["scars"] = ["x", -1, 4]
    m.load_state(state)
    assert m.plots[0].scars == [4]
