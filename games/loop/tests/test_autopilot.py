"""GH-9 Autopilot: opt-in after the first closed loop, deterministic cycles from timestamps, upgrades, and saves."""
import copy
import json

import pytest

T0 = 1_800_000_000_000


@pytest.fixture
def clock(game_env):
    now = [T0]
    for part in ("loop_handlers", "loop_loading", "loop_autopilot"):
        game_env.module.sys.modules[part].now_ms = lambda: now[0]
    return now


def close_loop(env):
    env.chain.funds = 1000
    for _ in range(11):
        env.invest_circularity("recycle")
    env.advance_cycle()


def click(env, element_id):
    env.elements[element_id].dispatch("click", None)


def test_hidden_and_inert_until_the_loop_has_closed(game_env, clock):
    m = game_env.module
    assert game_env.elements["autopilot-panel"].hidden is True
    click(game_env, "autopilot-toggle-button")
    m.autopilot_tick(T0 + 10**7)
    assert game_env.chain.cycle_number == 1 and game_env.chain.auto_tier == 0
    close_loop(game_env)
    assert game_env.elements["autopilot-panel"].hidden is False


def test_cycles_follow_the_clock_and_advance_still_works(game_env, clock):
    m, chain = game_env.module, game_env.chain
    close_loop(game_env)
    click(game_env, "autopilot-toggle-button")
    assert chain.auto_on and chain.auto_tier == 1
    m.autopilot_tick(T0 + 59_000)
    assert chain.cycle_number == 2 and "next in 1 s" in game_env.elements["autopilot-status"].innerText
    m.autopilot_tick(T0 + 150_000)
    assert chain.cycle_number == 4 and chain.auto_last == T0 + 120_000
    game_env.advance_cycle()
    assert chain.cycle_number == 5
    click(game_env, "autopilot-toggle-button")
    m.autopilot_tick(T0 + 10**7)
    assert chain.cycle_number == 5


def test_upgrades_cost_funds_and_shorten_the_interval(game_env, clock):
    chain = game_env.chain
    close_loop(game_env)
    click(game_env, "autopilot-toggle-button")
    chain.funds = 499
    click(game_env, "autopilot-upgrade-button")
    assert chain.auto_tier == 1
    chain.funds = 2000
    click(game_env, "autopilot-upgrade-button")
    click(game_env, "autopilot-upgrade-button")
    assert chain.auto_tier == 3 and chain.funds == 0
    assert game_env.elements["autopilot-upgrade-button"].hidden is True
    assert game_env.module.interval_ms() == 15_000


def test_catch_up_is_capped_and_stops_at_the_last_cycle(game_env, clock):
    m, chain = game_env.module, game_env.chain
    close_loop(game_env)
    click(game_env, "autopilot-toggle-button")
    m.autopilot_tick(T0 + 10**10)
    assert chain.cycle_number == 2 + 200
    m.autopilot_tick(T0 + 10**10 + 1000)
    assert chain.cycle_number == 202  # the time beyond the cap is gone, not owed
    chain.cycle_number = 999
    m.autopilot_tick(T0 + 2 * 10**10)
    assert chain.cycle_number == 1000
    m.autopilot_tick(T0 - 5000)  # a clock set back owes nothing
    assert chain.cycle_number == 1000 and chain.auto_last == T0 - 5000


def test_a_chain_that_used_it_keeps_out_of_the_records(game_env, clock):
    m, chain = game_env.module, game_env.chain
    close_loop(game_env)
    best = dict(m.career_best["electronics"])
    click(game_env, "autopilot-toggle-button")
    m.autopilot_tick(T0 + 600_000)
    assert m.career_best["electronics"] == best
    assert m.patents_for(chain) == 1 and chain.franchise_ready() is False


def test_loading_makes_up_the_time_away_the_same_way_every_time(game_env, clock):
    m = game_env.module
    close_loop(game_env)
    click(game_env, "autopilot-toggle-button")
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["autopilot"] == {"on": True, "tier": 1, "last": T0}
    clock[0] = T0 + 185_000
    m.load_state(copy.deepcopy(saved))
    first = m.get_state()
    assert m.chain.cycle_number == 5 and m.load_report == []
    assert "ran 3 cycles" in game_env.elements["autopilot-message"].innerText
    m.load_state(copy.deepcopy(saved))
    assert m.get_state() == first


def test_old_and_broken_saves(game_env, clock):
    m = game_env.module
    plain = m.get_state()
    assert "autopilot" not in plain
    m.load_state(copy.deepcopy(plain))
    assert m.chain.auto_tier == 0 and m.get_state() == plain
    for bad in ("yes", {"tier": 9, "last": 0, "on": True}, {"tier": 1, "last": "now", "on": True}):
        data = copy.deepcopy(plain)
        data["autopilot"] = bad
        m.load_state(data)
        assert m.chain.auto_tier == 0 and m.chain.auto_on is False and m.load_report


def test_a_puzzle_never_runs_on_the_timer(game_env, clock):
    m = game_env.module
    close_loop(game_env)
    click(game_env, "autopilot-toggle-button")
    real = game_env.chain
    m.on_puzzle_start("first_link")
    m.autopilot_tick(T0 + 120_000)
    assert game_env.chain.cycle_number == 1 and real.cycle_number == 2
    assert game_env.elements["autopilot-panel"].hidden is True
    click(game_env, "puzzle-leave-button")
    m.autopilot_tick(T0 + 120_000)
    assert real.cycle_number == 4


def test_rewinding_does_not_make_the_timer_owe_the_cycle_again(game_env, clock):
    m, chain = game_env.module, game_env.chain
    close_loop(game_env)
    click(game_env, "autopilot-toggle-button")
    m.autopilot_tick(T0 + 60_000)
    assert chain.cycle_number == 3 and chain.rewind()
    m.autopilot_tick(T0 + 61_000)
    assert chain.cycle_number == 2 and chain.auto_last == T0 + 60_000
