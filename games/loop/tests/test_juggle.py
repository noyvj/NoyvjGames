"""GH-27 Two-chain juggling: two goods categories on one purse and one damage meter, by-products spilling across, partners
serving one side a cycle. An optional mode that never touches the chain in play."""

import pytest


def click(env, element_id):
    env.elements[element_id].dispatch("click", None)


def j(env):
    return env.module.juggle


def test_it_starts_fresh_and_leaves_the_save_alone(game_env):
    assert j(game_env).is_fresh()
    assert "juggle" not in game_env.module.get_state()
    assert "Cycle 1" in game_env.elements["juggle-status"].innerText


def test_an_investment_spills_into_the_other_chain_and_one_purse_pays(game_env):
    click(game_env, "juggle-0-recycle")
    state = j(game_env)
    assert state.funds == 200 - 30
    assert state.supply(0) == 5 and state.supply(1) == pytest.approx(1.25)
    assert game_env.chain.funds == 300 and game_env.chain.circular_supply() == 0


def test_partners_serve_one_side_a_cycle_on_a_fixed_rotation(game_env):
    side = game_env.module.juggle_side
    assert [side("trade", c) for c in range(1, 7)] == [0, 1, 0, 1, 0, 1]
    assert [side("regional", c) for c in range(1, 7)] == [1, 1, 0, 0, 1, 1]
    assert [side("overseas", c) for c in range(1, 7)] == [0, 0, 0, 1, 1, 1]
    click(game_env, "juggle-trade-buy")
    state = j(game_env)
    assert state.imported(0) == 4 and state.imported(1) == 0
    click(game_env, "juggle-advance")
    assert state.imported(0) == 0 and state.imported(1) == 4


def test_both_chains_share_one_damage_meter(game_env):
    click(game_env, "juggle-advance")
    state = j(game_env)
    assert state.extracted == 100 and state.damage_fraction() == pytest.approx(0.1)
    assert state.funds == pytest.approx(200 + 400 - 200)


def test_closing_both_is_recorded_and_kept_after_a_restart(game_env):
    state = j(game_env)
    state.funds = 2000
    for side in (0, 1):
        for _ in range(8):
            click(game_env, f"juggle-{side}-recycle")
    assert state.both_closed()
    click(game_env, "juggle-advance")
    assert state.closed_at == 1 and state.best == 1 and state.streak == 1
    click(game_env, "juggle-reset")
    assert j(game_env).cycle == 1 and j(game_env).best == 1 and not any(j(game_env).partners)
    assert game_env.module.achievement_ids_earned() == []


def test_goods_change_only_before_the_first_cycle_and_stay_different(game_env):
    for _ in range(5):
        click(game_env, "juggle-0-goods")
        assert j(game_env).cats[0] != j(game_env).cats[1]
    click(game_env, "juggle-advance")
    cats = list(j(game_env).cats)
    click(game_env, "juggle-0-goods")
    assert j(game_env).cats == cats


def test_it_saves_loads_and_is_shared_by_every_slot(game_env):
    click(game_env, "juggle-0-reuse")
    click(game_env, "juggle-overseas-buy")
    click(game_env, "juggle-advance")
    saved = game_env.module.get_state()
    block = saved["juggle"]
    game_env.module.load_juggle(None)
    game_env.module.load_state(saved)
    assert game_env.module.get_state()["juggle"] == block
    assert not game_env.elements["load-note-list"].innerHTML
    game_env.elements["slot-1-button"].dispatch("click", None)
    assert game_env.module.get_state()["juggle"] == block


@pytest.mark.parametrize("key,bad", [("cycle", 0), ("funds", -1), ("cats", ["electronics", "electronics"]),
                                     ("owned", [[1]]), ("partners", [True, 0, 0]), ("best", "x")])
def test_a_damaged_block_loads_fresh_and_is_reported(game_env, key, bad):
    click(game_env, "juggle-0-reuse")
    saved = game_env.module.get_state()
    saved["juggle"][key] = bad
    game_env.module.load_state(saved)
    assert j(game_env).is_fresh()
    assert "Two-chain juggling" in game_env.elements["load-note-list"].innerHTML


def test_an_old_save_without_the_block_loads_fresh(game_env):
    saved = game_env.module.get_state()
    click(game_env, "juggle-advance")
    game_env.module.load_state(saved)
    assert j(game_env).is_fresh()
