"""R4-THPC-5: the Carbon Bank keeps a history of deposits and grants, saved only once there is one."""


def _earn(game_env):
    game = game_env.module
    game.region.capacity["preserve"] = 3
    game.region.funds = 1000
    game_env.advance_round() if hasattr(game_env, "advance_round") else game.on_advance_round()
    return game


def test_an_old_save_has_no_ledger_and_still_loads(game_env):
    game = game_env.module
    state = game.get_state()
    assert "carbon_ledger" not in state
    state["carbon_bank"] = 4
    assert game.load_state(state)
    assert game.carbon_bank == 4 and game.carbon_ledger == []


def test_a_deposit_is_recorded_and_round_trips(game_env):
    game = _earn(game_env)
    assert game.carbon_bank == 1
    [entry] = game.carbon_ledger
    assert entry[0] == game.region.round_number - 1 and entry[1] == "A" and entry[2] == 1 and entry[3] > 0
    state = game.get_state()
    game.carbon_ledger = []
    game.load_state(state)
    assert game.carbon_ledger == [entry]


def test_a_grant_is_a_negative_line_and_bad_lines_are_dropped(game_env):
    game = game_env.module
    game.carbon_bank = 12
    assert game.spend_carbon_credits("b")
    assert game.carbon_ledger[-1][1:3] == ["B", -10]
    state = game.get_state()
    state["carbon_ledger"] += [["x"], [1, "Z", 1, 0.1], [1, "A", True, 0.1], [2, "A", 1, 5]]
    game.load_state(state)
    assert [e[2] for e in game.carbon_ledger] == [-10]
