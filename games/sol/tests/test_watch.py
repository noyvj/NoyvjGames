"""QI-56: watch mode plays a copy. The real game, its save and the stored data are never touched."""

import json


def _dump(data):
    return json.dumps(data, sort_keys=True)


def _progressed(game):
    """A game with a few worlds open and some machines running."""
    data = game.get_state()
    data["unlocked_bodies"] = ["Mars", "Moon"]
    data["planet_state"]["Earth"].update(resource_count=500.0, generator_count=6, recycler_count=3)
    data["planet_state"]["Mars"].update(resource_count=200.0, generator_count=2, recycler_count=1)
    game.load_state(data)
    return json.loads(_dump(game.get_state()))


def test_the_copy_plays_and_the_real_game_comes_back_unchanged(game_env):
    game = game_env.module
    before = _progressed(game)
    stored = dict(game_env.local_storage._store)
    assert game.watch_start() is True and game.watch_is_active() is True
    lines = []
    for step in range(75):
        lines.append(game.watch_step())
        for _ in range(40):
            game.tick()
        if step % 20 == 0:
            assert game.get_state() == before  # a save or autosave while watching is the real game
            assert json.loads(game.get_save_state_json()) == before
    assert any(line.startswith("Travelled to ") for line in lines)
    assert any("recycler" in line or "generator" in line for line in lines)
    assert "Starting again from your game." in lines
    assert game_env.local_storage._store == stored
    assert game.watch_stop() is True and game.watch_is_active() is False
    assert game.get_state() == before
    assert game.watch_step() == ""


def test_a_fresh_game_earns_nothing_by_being_watched(game_env):
    game = game_env.module
    before = json.loads(_dump(game.get_state()))
    game.watch_start()
    for _ in range(50):
        game.watch_step()
        for _ in range(40):
            game.tick()
    game.watch_stop()
    after = json.loads(_dump(game.get_state()))
    assert after == before and after["achievements_earned"] == []


def test_loading_a_save_ends_watching(game_env):
    game = game_env.module
    before = _progressed(game)
    game.watch_start()
    game.watch_step()
    game.load_state(json.loads(_dump(before)))
    assert game.watch_is_active() is False and game.get_state() == before


def test_it_does_not_start_during_a_scarcity_run(game_env):
    game = game_env.module
    assert game.start_scarcity_run("2026-10-05", today="2026-10-08") is True
    assert game.watch_start() is False and game.watch_is_active() is False
    game.leave_scarcity_run()
    assert game.watch_start() is True
    game.watch_stop()
