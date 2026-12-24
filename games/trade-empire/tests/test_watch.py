"""QI-56: watch mode plays a copy. The real corporation and its save are never touched."""

import json


def _dump(data):
    return json.dumps(data, sort_keys=True)


def _watch_for(env, rounds, ticks=3):
    for _ in range(rounds):
        env.module.watch_step()
        env.tick(ticks)


def test_the_caretaker_runs_a_copy_and_the_real_game_comes_back_unchanged(game_env):
    game = game_env.module
    game_env.load("1")
    game_env.depart("ferrum", "1")
    game_env.tick(7)
    before = _dump(game.get_state())
    assert game.watch_start() is True and game.watch_is_active() is True
    assert game.sandbox_is_active() is False  # no sandbox banner, no endless credits
    assert game.total_profit < 1000
    for _round in range(500):
        game.watch_step()
        game_env.tick(3)
        if _round % 50 == 0:
            assert _dump(game.get_state()) == before  # a save or autosave while watching is the real game
    assert {"automation_slot", "galaxy_expansion"} <= game.unlocked_research
    assert game.endgame_reached and all(ship.purchased for ship in game.ships.values())
    assert game.watch_stop() is True
    assert game.watch_is_active() is False and game.sandbox_active is False
    assert _dump(game.get_state()) == before
    assert game.watch_step() == ""


def test_the_real_game_carries_on_after_watching(game_env):
    game = game_env.module
    assert game.watch_start()
    _watch_for(game_env, 20)
    game.watch_stop()
    game_env.load("1")
    assert game_env.ship("1").cargo_qty > 0
    assert game.total_profit == 0 and not game.unlocked_research


def test_loading_a_save_or_opening_the_sandbox_ends_watching(game_env):
    game = game_env.module
    saved = game.get_state()
    before = _dump(saved)
    game.watch_start()
    _watch_for(game_env, 5)
    assert game.load_state(json.loads(before)) is True
    assert game.watch_is_active() is False and game.sandbox_active is False
    game.watch_start()
    _watch_for(game_env, 5)
    assert game.sandbox_enter() is True
    assert game.sandbox_is_active() is True and game.watch_is_active() is False
    assert game.sandbox_leave() is True
    assert _dump(game.get_state()) == before
    game.sandbox_enter()
    assert game.watch_start() is True and game.total_profit < 1000  # watching the real game, not the sandbox
    game.watch_stop()
    assert _dump(game.get_state()) == before
