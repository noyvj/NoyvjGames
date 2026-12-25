"""QI-56: watch mode plays a copy. The real run, its records and the stored data are never touched."""

import json


def _dump(data):
    return json.dumps(data, sort_keys=True)


def test_the_caretaker_runs_a_copy_and_the_real_run_comes_back_unchanged(game_env):
    game = game_env.module
    real = game.run
    real.invest_growth()
    before = _dump(game.get_state())
    stored = dict(game_env.local_storage._data)
    progress, meta = dict(game.achievement_progress), _dump(game.meta)
    history = list(game.run_history)
    assert game.watch_start() is True and game.watch_is_active() is True
    assert game.run is not real
    lines = []
    for step in range(30):
        lines.append(game.watch_step())
        assert game.run.is_complete() is False  # a watched run never finishes
        if step % 7 == 0:
            assert _dump(game.get_state()) == before  # a save or autosave while watching is the real game
    assert any(line.startswith("Event ") for line in lines) and "Starting again from your settlement." in lines
    assert game_env.local_storage._data == stored
    assert game.watch_stop() is True and game.watch_is_active() is False
    assert game.run is real and _dump(game.get_state()) == before
    assert dict(game.achievement_progress) == progress and _dump(game.meta) == meta and game.run_history == history
    assert game.watch_step() == ""


def test_a_finished_run_is_watched_as_a_fresh_one(game_env):
    game = game_env.module
    while not game.run.is_complete():
        game.run.resolve_next_event()
    real = game.run
    game.watch_start()
    assert game.run.event_index == 0 and game.run.run_number == real.run_number
    game.watch_stop()
    assert game.run is real


def test_loading_a_save_ends_watching(game_env):
    game = game_env.module
    before = json.dumps(game.get_state())
    game.watch_start()
    game.watch_step()
    game.load_state(json.loads(before))
    assert game.watch_is_active() is False and game.run.event_index == 0
