"""QA-2: hand-edited saves must never crash or stall the game: each is refused with the recovery panel or loads with a
safe value in that place, and the game can be played on."""
import copy

import pytest


def _state(game_env):
    game_env.module.farm.funds = 5000
    for _ in range(4):
        game_env.grow_herd()
    for measure in ("feed", "caps", "capture"):
        game_env.invest_decoupling(measure)
    game_env.advance_round()
    return game_env.module.get_state()


def _play(game_env):
    game_env.advance_round()
    game_env.grow_herd()
    game_env.module.render()
    game_env.module.get_state()


@pytest.mark.parametrize("key, value", [
    ("certification_streak", None), ("certification_streak", "3"),
    ("decoupling_investment", {"feed": 1, "x": "y"}), ("decoupling_investment", {"feed": 1, "zzz": None}),
    ("lever_log", [[1, [], 2]]), ("policy_history", [[1, [], {}]]), ("map_plots", {"0,0": []}),
    ("poultry_size", 1e308), ("round_number", 4.0), ("herd_size", 3.0),
])
def test_a_wrong_type_or_size_is_taken_safely(game_env, key, value):
    state = _state(game_env)
    state[key] = value
    game_env.module.load_state(copy.deepcopy(state))
    _play(game_env)
    assert isinstance(game_env.module.farm.round_number, int)
    assert set(game_env.module.farm.decoupling_investment) == {"feed", "caps", "capture"}


@pytest.mark.parametrize("key, value", [
    ("round_number", 1e308), ("herd_size", 10**9), ("methane", 1e308), ("counterfactual_methane", 1e308),
    ("decoupling_investment", {"capture": 1e308}), ("methane_history", [0.0, 1e308]), ("funds", -1e300),
])
def test_an_absurdly_big_number_is_refused_and_can_be_replaced_with_a_default(game_env, key, value):
    state = _state(game_env)
    before = game_env.module.get_state()
    state[key] = value
    with pytest.raises(ValueError):
        game_env.module.load_state(copy.deepcopy(state))
    assert game_env.module.get_state() == before
    game_env.elements["save-recovery-defaults-button"].dispatch("click", None)
    _play(game_env)


def test_the_cow_title_still_names_the_same_animal(game_env):
    farm = game_env.module.farm
    farm.funds = 100000
    for _ in range(12):
        game_env.grow_herd()
        game_env.advance_round()
    name, served = game_env.module.cow_roster()[4]
    assert game_env.module.pasture_cow_title(5) == f"{name}, animal #5, {served} rounds on the farm"
    assert game_env.module.pasture_cow_title(99) == ""
