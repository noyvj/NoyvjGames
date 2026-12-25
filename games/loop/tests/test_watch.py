"""QI-56: watch mode plays a copy. The real chain and its save are never touched."""

import json


def _dump(data):
    return json.dumps(data, sort_keys=True)


def test_the_caretaker_runs_a_copy_and_the_real_chain_comes_back_unchanged(game_env):
    game = game_env.module
    game.chain.invest_circularity("repair")
    game.on_advance_cycle()
    real = game.chain
    history = list(game.narrator_history)
    before = _dump(game.get_state())
    assert game.watch_start() is True and game.watch_is_active() is True
    assert game.chain is not real and game.parked_chain is real
    for cycle in range(25):
        assert game.watch_step().startswith("Cycle ")
        if cycle % 8 == 0:
            assert _dump(game.get_state()) == before  # a save or autosave while watching is the real chain
    assert game.chain.is_loop_closed() and game.chain.total_produced > real.total_produced
    assert game.best_ghost is None or game.best_ghost["trace"]["turns"] < 4
    assert game.watch_stop() is True and game.watch_is_active() is False
    assert game.chain is real and game.parked_chain is None and _dump(game.get_state()) == before
    assert game.narrator_history == history
    assert game.watch_step() == ""


def test_watching_a_puzzle_keeps_the_attempt(game_env):
    game = game_env.module
    real = game.chain
    before = _dump(game.get_state())
    game.enter_daily("2026-12-24")
    attempt = game.chain
    game.watch_start()
    assert game.chain.puzzle is None and game.parked_chain is real
    game.watch_step()
    assert _dump(game.get_state()) == before
    game.watch_stop()
    assert game.chain is attempt and game.parked_chain is real


def test_the_copy_starts_again_after_a_long_while(game_env):
    game = game_env.module
    game.watch_start()
    lines = [game.watch_step() for _ in range(40)]
    assert "Starting again from your chain." in lines
    assert game.chain.cycle_number < 12
    game.watch_stop()


def test_loading_a_save_ends_watching(game_env):
    game = game_env.module
    real = game.chain
    before = json.dumps(game.get_state())
    game.watch_start()
    game.watch_step()
    game.load_state(json.loads(before))
    assert game.watch_is_active() is False and game.chain is real and game.parked_chain is None
    assert game.chain.cycle_number == 1
