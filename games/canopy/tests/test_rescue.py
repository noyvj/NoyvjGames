"""R4-PC-1: displaced animals wait, are carried by two taps, and earn a shelter badge per kind."""

import json

from gb_helpers import make_mature


def _clear_with_wildlife(env, index):
    m = env.module
    plot = make_mature(m, index)
    plot.biodiversity = 1.0
    env.select(index)
    env.clear()


def test_clearing_a_plot_with_wildlife_leaves_an_animal_waiting_and_an_empty_one_does_not(game_env):
    m = game_env.module
    game_env.select(3)
    game_env.clear()
    assert m.rescue_waiting == [] and game_env.elements["rescue-strip"].hidden
    _clear_with_wildlife(game_env, 1)
    assert m.rescue_waiting == [1] and not game_env.elements["rescue-strip"].hidden
    game_env.tick(500)
    assert m.rescue_waiting == [1]  # nothing is timed: it simply waits


def test_two_taps_rehome_it_on_a_mature_plot_and_give_one_badge_per_kind(game_env):
    m = game_env.module
    _clear_with_wildlife(game_env, 1)
    make_mature(m, 8)
    m.render()
    game_env.elements["rescue-animal-0"].dispatch("click", None)
    assert m.held_animal()[1] == "fox" and "plot-shelter" in game_env.elements["plot-8"].className
    m.plots[9].clear()
    game_env.select(9)  # bare, not mature: the animal stays in hand
    assert m.rescue_waiting[0] == 1 and m.held_animal()
    game_env.select_tile_click(8)
    assert m.rescue_waiting == [] and m.held_animal() is None
    data = json.loads(m.rescue_json())
    assert [b["name"] for b in data["badges"] if b["have"]] == ["fox"] and data["rescues"] == 1


def test_tapping_the_animal_twice_puts_it_down_and_undo_takes_it_back(game_env):
    m = game_env.module
    _clear_with_wildlife(game_env, 1)
    m.pick_up_animal(0)
    m.pick_up_animal(0)
    assert m.held_animal() is None
    assert m.undo_last_clear() and m.rescue_waiting == []


def test_a_projection_never_displaces_anything(game_env):
    m = game_env.module
    plot = make_mature(m, 1)
    plot.biodiversity = 1.0
    m.projected_value(plot, 20, clear_first=True)
    m.payback_seasons(plot)
    assert m.rescue_waiting == []


def test_waiting_animals_are_saved_only_while_there_are_some(game_env):
    m = game_env.module
    old = json.loads(json.dumps(m.get_state()))
    assert "rescue" not in old
    _clear_with_wildlife(game_env, 1)
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["rescue"] == [1]
    m.load_state(old)
    assert m.rescue_waiting == []
    m.load_state(saved)
    assert m.rescue_waiting == [1]
    m.load_state({**saved, "rescue": [1, "x", -4, 9999, True]})
    assert m.rescue_waiting == [1]
    m.reset_session()
    assert m.rescue_waiting == []
