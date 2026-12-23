"""GC-7 the siting map: an opt-in mode where power plants stand on tiles of a small seeded map."""

import pytest

SEED = "GRID-BCDFG"


def _on(game_env):
    state = game_env.state
    state.seed = SEED
    assert state.set_map(True)
    state.funds = 5000
    return state


def _tile(state, terrain, far=False):
    return next(i for i in range(36) if state.map_terrain(i) == terrain and state.map_far(i) == far)


def test_the_layout_comes_from_the_seed_and_has_every_terrain(game_env):
    layout = game_env.module.map_layout
    tiles, city = layout(SEED)
    assert layout(SEED) == (tiles, city) and tiles[city] == "city" and city in (7, 10, 25, 28)
    assert tiles.count("ridge") == 7 and tiles.count("desert") == 7 and 5 <= tiles.count("river") <= 6
    assert len({tuple(layout(f"GRID-{c}BCDF")[0]) for c in "BCDFGHJK"}) > 4


def test_it_is_off_by_default_and_saves_nothing(game_env):
    state = game_env.state
    assert not state.map_on and state.build_plant("solar")
    assert not [k for k in game_env.module.get_state() if k.startswith("map")]
    assert not state.set_map(True)  # only before the first build
    game_env.module.render()
    assert "before the first build of a new run" in game_env.elements["map-status"].innerText


def test_building_needs_a_picked_tile_and_a_tile_holds_three(game_env):
    state = _on(game_env)
    assert not state.build_plant("solar") and state.build_block_reason("solar").startswith("Pick a tile")
    assert state.build_plant("battery")
    assert not state.map_select(state.map_city())
    assert state.map_select(_tile(state, "desert"))
    for _ in range(3):
        assert state.build_plant("solar")
    assert not state.build_plant("solar") and "full" in state.build_block_reason("solar")


def test_tile_quality_and_distance_change_the_output(game_env):
    state = _on(game_env)
    ridge = _tile(state, "ridge")
    assert state.map_factor("wind", ridge) == 1.25 and state.map_factor("solar", ridge) == 0.9
    assert state.map_factor("coal", ridge) == 1.0
    far = next(i for i in range(36) if state.map_far(i))
    near_value = state.map_factor("gas", far)
    assert near_value == pytest.approx(0.8)
    state.map_select(far)
    state.build_plant("gas")
    base = state.total_capacity()
    assert state.effective_capacity_for_revenue() == pytest.approx(base * 0.8)
    funds = state.funds
    assert state.buy_line(far) and state.funds == funds - 60 and not state.buy_line(far)
    assert state.effective_capacity_for_revenue() == pytest.approx(base)


def test_coal_beside_the_city_costs_a_little_each_round(game_env):
    state = _on(game_env)
    beside = next(i for i in range(36) if state.map_beside_city(i))
    state.map_select(beside)
    state.build_plant("coal")
    assert state.map_pushback_cost() == 4
    funds = state.funds
    state.advance_round(rng=lambda: 1.0, age_rng=lambda: 1.0)
    met = min(state.round_snapshots[-1]["demand"], 20 * state.map_factor("coal", beside))
    assert state.funds == pytest.approx(funds + met * 2 - 4)
    assert state.last_round_recap["map_pushback"] == 4


def test_retiring_takes_the_picked_tiles_unit_and_losses_keep_sites_in_step(game_env):
    state = _on(game_env)
    first, second = _tile(state, "desert"), _tile(state, "ridge")
    for tile in (first, second):
        state.map_select(tile)
        state.build_plant("solar")
    state.map_select(first)
    assert state.retire_plant("solar") and state.map_sites == [["solar", second]]
    state.plant_counts["solar"] = 0
    state.map_sync()
    assert state.map_sites == []
    state.map_select(first)
    state.build_plant("solar")
    assert state.undo_last_build() and state.map_delivery_change() == 0 and state.map_sites == []


def test_turning_it_off_before_the_first_build_refunds_the_lines(game_env):
    state = _on(game_env)
    far = next(i for i in range(36) if state.map_far(i))
    state.map_select(far)
    assert state.buy_line(far) and state.funds == 4940
    assert state.set_map(False) and state.funds == 5000 and state.map_lines == []


def test_it_saves_loads_and_an_old_or_damaged_save_is_safe(game_env):
    g = game_env.module
    old = g.get_state()
    state = _on(game_env)
    tile = _tile(state, "desert")
    state.map_select(tile)
    state.build_plant("solar")
    saved = g.get_state()
    assert saved["map_on"] and saved["map_sites"] == [["solar", tile]]
    g.load_state(old)
    assert not game_env.state.map_on and game_env.state.map_sites == []
    g.load_state(saved)
    assert game_env.state.map_on and game_env.state.map_sites == [["solar", tile]]
    saved["map_sites"] = [["solar", 99], ["dragon", 1], "x", ["solar", True]]
    saved["map_lines"] = [1, 1, -4, "2"]
    g.load_state(saved)
    assert game_env.state.map_sites == [] and game_env.state.map_lines == [1]


def test_the_panel_shows_the_map_and_the_clicks_work(game_env):
    elements = game_env.elements
    game_env.state.seed = SEED
    elements["map-toggle-button"].dispatch("click", None)
    assert game_env.state.map_on and not elements["map-grid"].hidden
    state = game_env.state
    tile = _tile(state, "desert")
    elements[f"map-tile-{tile}"].dispatch("click", None)
    assert state.map_selected == tile and "desert" in elements["map-info"].innerText
    elements["solar-build-button"].dispatch("click", None)
    assert state.map_sites == [["solar", tile]] and "1 Solar" in elements["map-info"].innerText
    assert elements[f"map-tile-{tile}"].getAttribute("aria-pressed") == "true"
    assert elements[f"map-tile-{state.map_city()}"].disabled
    assert elements["map-toggle-button"].disabled


def test_the_daily_grid_and_campaign_levels_leave_the_map_off(game_env):
    g = game_env.module
    state = _on(game_env)
    assert state.start_daily_grid("2026-10-20") and not state.map_on
    state.daily_date = ""
    assert state.set_map(True) and state.start_campaign_level("coal_town") and not state.map_on
    assert not state.set_map(True)
    assert g.GridState().map_on is False
