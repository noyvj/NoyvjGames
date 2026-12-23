"""GD-7 Reef Builder: a 3x4 reef plot where Reduction points plant corals that grow, lift fishing yield, soften storm
surge and bleach (without ever being lost) in acid water. Engine in tide_model_extras.py, board in tide_reef.py."""
import copy

import pytest

from .pagefiles import game_css


class Target:
    """A stand-in for the clicked button: only getAttribute is read by the board's click handler."""

    def __init__(self, **attrs):
        self.attrs = {k.replace("_", "-"): str(v) for k, v in attrs.items()}

    def getAttribute(self, name):
        return self.attrs.get(name)


class Click:
    def __init__(self, target):
        self.target = target


def click(game_env, action, arg=None):
    attrs = {"data_action": action}
    if arg is not None:
        attrs["data_arg"] = arg
    game_env.elements["tide-boards"].dispatch("click", Click(Target(**attrs)))


@pytest.fixture
def store(game_env, monkeypatch):
    values = {}
    monkeypatch.setattr(game_env.module, "_read_local_storage_item", lambda key: values.get(key))
    monkeypatch.setattr(game_env.module, "_write_local_storage_item", lambda key, value: values.__setitem__(key, value))
    return values


def give_points(state, n):
    state.capacity["reduction"] = n


def test_a_fresh_reef_is_empty_and_changes_nothing(game_env):
    state = game_env.state
    assert state.reef == [0] * 12 and state.reef_points_free() == 0
    assert state.reef_fish_bonus() == 0 and state.reef_surge_cut() == 0
    assert state.reef_boost(0.6) == 0.6
    assert state.plant_coral(0) is False


def test_each_reduction_investment_is_one_reef_point_and_planting_spends_it(game_env):
    state = game_env.state
    give_points(state, 2)
    assert state.reef_points_free() == 2
    assert state.plant_coral(5) is True and state.reef[5] == 1
    assert state.reef_points_free() == 1
    assert state.plant_coral(5) is False  # an occupied tile
    assert state.plant_coral(6) is True
    assert state.plant_coral(7) is False  # no point left
    assert state.capacity["reduction"] == 2  # planting never takes away the acidity relief itself


@pytest.mark.parametrize("bad", [-1, 12, 99, True, False, "3", None, 2.0])
def test_planting_rejects_anything_that_is_not_a_tile_index(game_env, bad):
    give_points(game_env.state, 5)
    assert game_env.state.plant_coral(bad) is False
    assert game_env.state.reef == [0] * 12


def test_corals_grow_one_stage_a_season_up_to_three(game_env):
    state = game_env.state
    give_points(state, 1)
    state.plant_coral(0)
    stages = []
    for _ in range(4):
        state.advance_season()
        stages.append(state.reef[0])
    assert stages == [2, 3, 3, 3]


def test_adjacent_healthy_tiles_count_as_pairs_but_not_across_a_row_edge_or_diagonally(game_env):
    state = game_env.state
    state.reef = [1, 1, 0, 0,   0, 0, 0, 0,   0, 0, 0, 0]
    assert state.reef_pairs() == 1
    state.reef = [0, 0, 0, 1,   1, 0, 0, 0,   0, 0, 0, 0]  # tile 3 ends row one, tile 4 starts row two: not neighbours
    assert state.reef_pairs() == 0
    state.reef = [1, 0, 0, 0,   0, 1, 0, 0,   0, 0, 0, 0]  # diagonal
    assert state.reef_pairs() == 0
    state.reef = [1, 0, 0, 0,   1, 0, 0, 0,   1, 0, 0, 0]  # a column of three: two pairs
    assert state.reef_pairs() == 2
    state.reef = [1, 1, 0, 0,   1, 1, 0, 0,   0, 0, 0, 0]  # a 2x2 block: four pairs
    assert state.reef_pairs() == 4


def test_fish_bonus_and_surge_cut_are_computed_from_stage_and_adjacency_and_capped(game_env):
    state = game_env.state
    state.reef = [2, 2, 0, 0,   0, 0, 0, 0,   0, 0, 0, 0]  # stages 4, one pair
    assert abs(state.reef_fish_bonus() - (4 * 0.01 + 1 * 0.01)) < 1e-9
    assert abs(state.reef_surge_cut() - 4 * 0.02) < 1e-9
    state.reef = [3] * 12
    assert state.reef_fish_bonus() == 0.20 and state.reef_surge_cut() == 0.25


def test_the_reef_lifts_a_low_fishing_yield_but_never_above_full(game_env):
    state = game_env.state
    state.acidity_history = [25.0] * 8  # the lagged acidity that drags the yield down
    plain = state.fish_yield_multiplier()
    state.reef = [3] * 12
    boosted = state.fish_yield_multiplier()
    assert plain < boosted <= 1.0
    assert abs(boosted - min(1.0, plain * 1.2)) < 1e-9
    state.acidity_history = []  # full yield stays at exactly 100%
    assert state.fish_yield_multiplier() == 1.0


def test_the_lag_still_hides_the_damage_for_the_same_seasons(game_env):
    """The reef softens the fall; it does not remove the delay (the standing rule of Tide)."""
    state = game_env.state
    state.reef = [3] * 12
    state.acidity_history = [30.0]  # too short for the lag to arrive: still a flat 100%
    lag = state._effective_fish_lag()
    assert len(state.acidity_history) < lag and state.fish_yield_multiplier() == 1.0


def test_a_healthy_reef_softens_the_storm_surge(game_env):
    state = game_env.state
    bare = state.storm_surge_strength()
    state.reef = [3] * 12
    assert abs(state.storm_surge_strength() - bare * 0.75) < 1e-9


def test_acid_water_bleaches_every_living_coral_and_clear_water_brings_them_back(game_env):
    state = game_env.state
    state.reef = [3, 2, 1, 0,   0, 0, 0, 0,   0, 0, 0, 0]
    state.acidity = 16.0
    state._advance_reef()
    assert state.reef[:4] == [-1, -1, -1, 0]  # bleached, the empty tile stays empty
    assert state.reef_fish_bonus() == 0 and state.reef_surge_cut() == 0
    assert state.reef_planted() == 3  # nothing was removed
    state._advance_reef()
    assert state.reef[:3] == [-1, -1, -1]  # still acid: still bleached
    state.acidity = 4.0
    state._advance_reef()
    assert state.reef[:3] == [1, 1, 1]  # back as young corals, no point was lost
    assert any("bleached" in line for line in state.ticker_log)
    assert any("coming back" in line for line in state.ticker_log)


def test_bleaching_only_happens_at_the_threshold_or_above(game_env):
    state = game_env.state
    state.reef = [2] + [0] * 11
    state.acidity = 14.9
    state._advance_reef()
    assert state.reef[0] == 3
    state.acidity = 15.0
    state._advance_reef()
    assert state.reef[0] == -1


def test_the_season_advance_runs_the_reef_after_the_new_acidity_is_known(game_env):
    state = game_env.state
    state.capacity["output"] = 10  # +20 acidity in one season
    state.reef = [2] + [0] * 11
    state.advance_season()
    assert state.acidity >= 15 and state.reef[0] == -1


def test_a_reef_save_round_trip_writes_the_key_only_once_a_coral_is_planted(game_env):
    m = game_env.module
    assert "reef" not in m.get_state()
    game_env.state.reef = [1, 2, 3, -1, 0, 0, 0, 0, 0, 0, 0, 0]
    data = copy.deepcopy(m.get_state())
    assert data["reef"] == [1, 2, 3, -1, 0, 0, 0, 0, 0, 0, 0, 0]
    game_env.state.reef = [0] * 12
    m.load_state(copy.deepcopy(data))
    m.load_state(copy.deepcopy(data))
    assert game_env.state.reef == [1, 2, 3, -1, 0, 0, 0, 0, 0, 0, 0, 0]


@pytest.mark.parametrize("bad", [None, "x", [1, 2], [0] * 13, [9] + [0] * 11, [True] + [0] * 11, [1.5] + [0] * 11, {"a": 1}])
def test_damaged_reef_data_loads_as_an_empty_reef(game_env, bad):
    m = game_env.module
    data = copy.deepcopy(m.get_state())
    data["reef"] = bad
    game_env.state.reef = [3] * 12
    assert m.load_state(data) is True
    assert game_env.state.reef == [0] * 12


def test_an_old_save_without_a_reef_key_loads_an_empty_reef(game_env):
    m = game_env.module
    data = copy.deepcopy(m.get_state())
    assert "reef" not in data
    game_env.state.reef = [1] * 12
    m.load_state(data)
    assert game_env.state.reef == [0] * 12


def test_the_board_draws_twelve_labelled_tiles_and_disables_the_ones_that_cannot_be_planted(game_env):
    m = game_env.module
    give_points(game_env.state, 1)
    m.render()
    html = game_env.elements["reef-board-body"].innerHTML
    assert html.count('class="reef-tile ') == 12
    assert 'aria-disabled="true"' not in html  # one point is free, so every empty tile can be planted
    assert 'aria-label="Reef tile 1: empty. Plant a coral (1 reef point)."' in html
    game_env.state.plant_coral(0)
    m.render()
    html = game_env.elements["reef-board-body"].innerHTML
    assert 'aria-label="Reef tile 1: young coral (stage 1 of 3).' in html
    assert html.count('aria-disabled="true"') == 12  # no point left, and the planted one is occupied
    assert "No reef point free: invest in Reduction." in html


def test_bleached_tiles_are_drawn_with_a_cross_and_a_hatch_not_colour_alone(game_env):
    m = game_env.module
    game_env.state.reef = [-1] + [0] * 11
    m.render()
    html = game_env.elements["reef-board-body"].innerHTML
    assert "reef-tile--bleached" in html and "✖" in html and "bleached coral" in html
    assert "repeating-linear-gradient" in game_css().split(".reef-tile--bleached")[1][:200]


def test_a_warning_shows_while_acidity_is_at_the_bleaching_level(game_env):
    game_env.state.reef = [1] + [0] * 11
    game_env.state.acidity = 18.0
    game_env.module.render()
    assert "living corals bleach each season" in game_env.elements["reef-board-body"].innerHTML


def test_clicking_a_tile_plants_a_coral_and_the_page_redraws(game_env):
    give_points(game_env.state, 2)
    game_env.module.render()
    click(game_env, "reef-plant", 4)
    assert game_env.state.reef[4] == 1
    assert 'id="reef-tile-4" class="reef-tile reef-tile--1"' in game_env.elements["reef-board-body"].innerHTML
    assert game_env.elements["season-announcer"].innerText == "Planted a coral on reef tile 5."


def test_a_click_with_no_point_or_a_junk_tile_changes_nothing(game_env):
    game_env.module.render()
    click(game_env, "reef-plant", 4)
    click(game_env, "reef-plant", "x")
    click(game_env, "reef-plant", 40)
    assert game_env.state.reef == [0] * 12
