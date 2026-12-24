"""R4-CAMO-4: a phone comes back to the plot it was looking at, with its sheet; other screens and old saves do not change."""
import sys
import types


def _phone(matches=True):
    sys.modules["js"].window = types.SimpleNamespace(matchMedia=lambda query: types.SimpleNamespace(matches=matches))


def test_selecting_a_plot_on_a_phone_is_remembered_and_reapplied(game_env):
    module = game_env.module
    _phone()
    module.select_plot(9)
    module.open_plot_sheet()
    module.read_last_plot()
    module.selected_index = None
    module.plot_sheet_open = False
    assert module.apply_last_plot()
    assert module.selected_index == 9 and module.plot_sheet_open is True
    assert module.resumed_plot() == 9


def test_a_save_loaded_after_start_up_keeps_the_phone_on_its_plot_until_the_player_picks_one(game_env):
    module = game_env.module
    _phone()
    module.select_plot(4)
    module.close_plot_sheet()
    module.read_last_plot()
    saved = module.get_state()
    saved["selected_index"] = 20
    module.load_state(saved)
    assert module.selected_index == 4 and module.plot_sheet_open is False
    module.select_plot(2)
    module.load_state(saved)
    assert module.selected_index == 20


def test_nothing_is_stored_on_a_wide_screen_and_a_bad_note_is_ignored(game_env):
    module = game_env.module
    _phone(False)
    module.select_plot(9)
    assert game_env.local_storage.getItem("canopy-last-plot-v1") is None
    _phone()
    for bad in ("junk", "[1]", '{"index": "9", "cols": 6}', '{"index": 999, "cols": 6}', '{"index": 9, "cols": 8}'):
        game_env.local_storage.setItem("canopy-last-plot-v1", bad)
        module.read_last_plot()
        assert module.apply_last_plot() is False, bad
