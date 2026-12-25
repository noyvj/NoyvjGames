"""R4-PC-3: the Quiet Grove calm mode, and the journal that remembers activities."""


def test_no_requests_and_nothing_can_be_cleared(game_env):
    m = game_env.module
    assert m.set_quiet_grove(True) is True
    game_env.tick(60)
    assert m.pending_stakeholder_request is None
    game_env.select(0)
    assert game_env.elements["clear-button"].disabled is True
    game_env.clear()
    assert m.plots[0].state == m.PRESERVED and m.plots[0].value > 0
    assert m.paint_plot("clear", 1) is False
    m.set_quiet_grove(False)
    game_env.tick(20)
    assert m.pending_stakeholder_request is not None


def test_it_saves_only_when_on_and_a_new_forest_leaves_it(game_env):
    m = game_env.module
    assert "quiet_grove" not in m.get_state()
    m.set_quiet_grove(True)
    state = m.get_state()
    assert state["quiet_grove"] is True
    game_env.reset_session()
    assert m.quiet_grove is False
    m.load_state(state)
    assert m.quiet_grove is True
    state.pop("quiet_grove")
    m.load_state(state)
    assert m.quiet_grove is False


def test_it_is_refused_in_a_challenge(game_env):
    m = game_env.module
    game_env.change_challenge("pacifist")
    assert m.set_quiet_grove(True) is False and "challenge" in m.quiet_grove_blocked()


def test_the_journal_survives_damage(game_env):
    m = game_env.module
    assert m.grove_get("x", []) == [] and m.grove_add("x", "a") is True and m.grove_add("x", "a") is False
    assert m.grove_count("n") == 1 and m.grove_count("n", 2) == 3
    game_env.local_storage.setItem(m.GROVE_STORAGE_KEY, "[1")
    assert m.grove_get("x", []) == [] and m.grove_get("n", 0) == 0
