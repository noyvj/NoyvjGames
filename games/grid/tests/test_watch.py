"""QI-56: watch mode plays a copy. The real grid, its career and its save are never touched."""

import json


def _dump(data):
    return json.dumps(data, sort_keys=True)


def test_the_caretaker_plays_a_copy_and_the_real_grid_comes_back_unchanged(game_env):
    game = game_env.module
    game_env.build("coal")
    game_env.advance_round()
    real = game.state
    seed = real.seed
    before = _dump(game.get_state())
    assert game.watch_start() is True and game.watch_is_active() is True
    assert game.sandbox_is_active() is False  # no sandbox banner, no endless funds
    assert game.state is not real and game.state.seed != seed
    assert not isinstance(game.state, game.SandboxGridState) and game.state.funds < 100_000
    for _round in range(40):
        assert game.watch_step().startswith("Round ")
        if _round % 10 == 0:
            assert _dump(game.get_state()) == before  # a save or autosave while watching is the real grid
    assert game.state.round_number > 30 and game.state.total_capacity() > 100
    assert game.watch_stop() is True
    assert game.watch_is_active() is False and game.sandbox_active is False
    assert game.state is real and real.seed == seed and _dump(game.get_state()) == before
    assert game.watch_step() == ""


def test_the_copy_starts_again_after_a_long_while(game_env):
    game = game_env.module
    game.watch_start()
    lines = [game.watch_step() for _ in range(70)]
    assert "Starting again from your grid." in lines
    assert game.state.round_number < 20
    game.watch_stop()


def test_loading_a_save_or_opening_the_sandbox_ends_watching(game_env):
    game = game_env.module
    before = _dump(game.get_state())
    game.watch_start()
    game.watch_step()
    assert game.load_state(json.loads(before)) is True
    assert game.watch_is_active() is False and game.sandbox_active is False
    game.watch_start()
    game.watch_step()
    assert game.sandbox_enter() is True
    assert game.sandbox_is_active() is True and game.watch_is_active() is False
    assert game.watch_start() is True  # watching the real grid, not the sandbox one
    assert game.state.funds < 100_000 and not isinstance(game.state, game.SandboxGridState)
    game.watch_stop()
    assert _dump(game.get_state()) == before
