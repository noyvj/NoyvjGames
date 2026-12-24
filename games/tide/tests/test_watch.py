"""QI-56: watch mode plays a copy. The real settlement, its records and its save are never touched."""

import json


def _dump(data):
    return json.dumps(data, sort_keys=True)


def test_the_caretaker_plays_a_copy_and_the_real_settlement_comes_back_unchanged(game_env):
    game = game_env.module
    game_env.invest("output")
    game_env.advance_season()
    real = game.state
    before = _dump(game.get_state())
    almanac = _dump(game.almanac)
    best, note = game.best_coastline_saved, game.resume_note()
    assert game.watch_start() is True and game.watch_is_active() is True
    assert game.state is not real
    for season in range(40):
        assert game.watch_step().startswith("Season ")
        if season % 10 == 0:
            assert _dump(game.get_state()) == before  # a save or autosave while watching is the real settlement
            assert game.resume_note() == note
    assert game.state.season > 40 and game.state.capacity["adaptation"] >= 6
    assert game.watch_stop() is True and game.watch_is_active() is False
    assert game.state is real and _dump(game.get_state()) == before
    assert _dump(game.almanac) == almanac and game.best_coastline_saved == best
    assert game.watch_step() == ""


def test_watching_writes_nothing_to_this_device(game_env):
    import sys

    class Storage:
        writes = []

        def getItem(self, key):
            return None

        def setItem(self, key, value):
            self.writes.append(key)

    sys.modules["js"].localStorage = Storage()
    game = game_env.module
    game.watch_start()
    for _ in range(30):
        game.watch_step()
    game._write_local_storage_item("tide-test", "1")
    assert Storage.writes == []
    game.watch_stop()
    game._write_local_storage_item("tide-test", "1")
    assert "tide-test" in Storage.writes


def test_the_copy_starts_again_after_a_long_while(game_env):
    game = game_env.module
    game.watch_start()
    lines = [game.watch_step() for _ in range(70)]
    assert "Starting again from your settlement." in lines
    assert game.state.season < 20
    game.watch_stop()


def test_loading_a_save_ends_watching(game_env):
    game = game_env.module
    real = game.state
    before = _dump(game.get_state())
    game.watch_start()
    game.watch_step()
    game.load_state(json.loads(before))
    assert game.watch_is_active() is False and game.state is real
    assert _dump(game.get_state()) == before
