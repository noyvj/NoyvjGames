"""QI-56: watch mode plays a copy. The real farm and its save are never touched."""

import json


def _dump(data):
    return json.dumps(data, sort_keys=True)


def test_the_caretaker_runs_a_copy_and_the_real_farm_comes_back_unchanged(game_env):
    game = game_env.module
    game.on_grow_herd() if hasattr(game, "on_grow_herd") else game.farm.grow_herd()
    game.on_advance_round()
    real = game.farm
    before = _dump(game.get_state())
    assert game.watch_start() is True and game.watch_is_active() is True
    assert game.sandbox_is_active() is False  # no sandbox banner, no endless funds
    assert game.farm is not real and game.farm.funds < 100_000 and not game.farm.sandbox
    for season in range(40):
        assert game.watch_step().startswith("Round ")
        if season % 10 == 0:
            assert _dump(game.get_state()) == before  # a save or autosave while watching is the real farm
    assert game.farm.herd_size > 10 and game.farm.coupling_ratio() < 0.6
    assert game.watch_stop() is True and game.watch_is_active() is False and game.sandbox_active is False
    assert game.farm is real and _dump(game.get_state()) == before
    assert game.watch_step() == ""


def test_the_copy_starts_again_after_a_long_while(game_env):
    game = game_env.module
    game.watch_start()
    lines = [game.watch_step() for _ in range(60)]
    assert "Starting again from your farm." in lines
    assert game.farm.round_number < 20
    game.watch_stop()


def test_loading_a_save_or_opening_the_sandbox_ends_watching(game_env):
    game = game_env.module
    before = _dump(game.get_state())
    game.watch_start()
    game.watch_step()
    game.load_state(json.loads(before))
    assert game.watch_is_active() is False and game.sandbox_active is False
    game.watch_start()
    assert game.sandbox_enter() is True
    assert game.sandbox_is_active() is True and game.watch_is_active() is False
    assert game.watch_start() is True and game.farm.funds < 100_000
    game.watch_stop()
    assert _dump(game.get_state()) == before
