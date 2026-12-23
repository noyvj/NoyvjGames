"""GH-26 Landfill Mining: a start beside a waste heap that dig rigs feed into the loop, with a toxicity bill that Repair and
Reuse bring down. Its own scenario: filed in Past Chains, never in the records."""

import pytest


def start(env):
    env.elements["landfill-start-button"].dispatch("click", None)
    return env.chain


def rig(env, n=1):
    for _ in range(n):
        env.elements["landfill-rig-button"].dispatch("click", None)


def test_an_ordinary_chain_has_no_heap(game_env):
    chain = game_env.chain
    assert not chain.landfill and chain.heap_left() == 0 and not chain.buy_rig()
    assert game_env.elements["landfill-panel"].hidden
    assert "landfill" not in game_env.module.get_state()


def test_the_start_is_picked_before_the_first_cycle(game_env):
    chain = start(game_env)
    assert chain.landfill and chain.heap_left() == game_env.module.LANDFILL_HEAP
    assert not game_env.elements["landfill-panel"].hidden
    start(game_env)
    assert not chain.landfill
    game_env.advance_cycle()
    start(game_env)
    assert not game_env.chain.landfill


def test_a_rig_digs_the_heap_and_cannot_be_switched_off(game_env):
    chain = start(game_env)
    rig(game_env)
    assert chain.funds == 300 - 20 and chain.landfill_mined() == 8
    assert chain.circular_supply() == 8 and chain.new_extraction_needed() == 42
    assert chain.measure_supply("recycle") == 8
    start(game_env)
    assert chain.landfill
    game_env.advance_cycle()
    assert chain.heap_left() == game_env.module.LANDFILL_HEAP - 8 and chain.total_extracted == 42


def test_the_toxic_bill_falls_as_repair_and_reuse_grow(game_env):
    chain = start(game_env)
    rig(game_env)
    assert chain.toxic_cost_per_unit() == pytest.approx(1.5)
    before = chain.funds
    game_env.advance_cycle()
    assert chain.funds == pytest.approx(before + 250 - 42 * 2 - 8 * 1.5)
    chain.circularity_investment["reuse"] = 5  # 20 units = 40% of the target
    assert chain.toxic_cost_per_unit() == 0


def test_only_what_is_still_needed_is_dug_and_the_heap_runs_out(game_env):
    chain = start(game_env)
    chain.funds = 1000
    rig(game_env, 7)
    assert chain.landfill_mined() == 50 and chain.exportable_surplus() == 0
    chain.circularity_investment["recycle"] = 6
    assert chain.landfill_mined() == 20
    chain.landfill_dug = game_env.module.LANDFILL_HEAP - 5
    assert chain.landfill_mined() == 5
    game_env.advance_cycle()
    assert chain.heap_left() == 0 and chain.landfill_mined() == 0 and not chain.can_buy_rig()
    assert "cleared" in game_env.elements["landfill-status"].innerText


def test_rigs_are_capped(game_env):
    chain = start(game_env)
    chain.funds = 1000
    rig(game_env, 10)
    assert chain.landfill_rigs == game_env.module.LANDFILL_RIG_MAX


def test_it_stays_out_of_the_records(game_env):
    chain = start(game_env)
    chain.funds = 1000
    rig(game_env, 7)
    for _ in range(6):
        game_env.advance_cycle()
    assert not chain.franchise_ready()
    earned = game_env.module.achievement_ids_earned()
    assert set(earned) <= game_env.module.CAREER_WIDE_ACHIEVEMENTS
    state = game_env.module.get_state()
    assert "best" not in state.get("career", {}) or not state["career"]["best"]
    game_env.reset_chain()
    record = game_env.module.get_state()["past_chains"][-1]
    assert record["landfill"] is True
    assert "landfill start" in game_env.module.past_chain_line(1, record)
    assert not game_env.chain.landfill


def test_it_saves_and_loads(game_env):
    start(game_env)
    rig(game_env, 2)
    game_env.advance_cycle()
    saved = game_env.module.get_state()
    assert saved["landfill"] == {"rigs": 2, "dug": 16.0}
    game_env.reset_chain()
    game_env.module.load_state(saved)
    assert game_env.chain.landfill and game_env.chain.landfill_rigs == 2 and game_env.chain.heap_left() == 584
    assert not game_env.elements["load-note-list"].innerHTML


@pytest.mark.parametrize("bad", ["x", {"rigs": 99, "dug": 0}, {"rigs": 1, "dug": -1}, {"rigs": True, "dug": 1}, {"dug": 1}])
def test_a_bad_value_loads_as_an_ordinary_chain_and_is_reported(game_env, bad):
    saved = game_env.module.get_state()
    saved["landfill"] = bad
    game_env.module.load_state(saved)
    assert not game_env.chain.landfill and game_env.chain.landfill_rigs == 0
    assert "Landfill mining" in game_env.elements["load-note-list"].innerHTML


def test_a_rewind_gives_the_heap_back(game_env):
    start(game_env)
    rig(game_env)
    game_env.advance_cycle()
    game_env.elements["rewind-button"].dispatch("click", None)
    assert game_env.chain.heap_left() == game_env.module.LANDFILL_HEAP and game_env.chain.landfill_rigs == 1
