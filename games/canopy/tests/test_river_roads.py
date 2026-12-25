"""R4-CA-1: the river maps, a level set of their own; ordinary forests keep the pinned numbers."""

import json


def _grow(m, index, ticks):
    plot = m.plots[index]
    start = plot.value
    for _ in range(ticks):
        plot.accrue_tick()
    return plot.value - start


def test_an_ordinary_forest_has_no_river_and_no_save_key(game_env):
    m = game_env.module
    assert m.land_map is None and m.land_growth_multiplier(m.plots[0]) == 1.0
    assert "land_map" not in m.get_state()


def test_a_river_map_blocks_its_column_and_the_banks_grow_20_percent_faster(game_env):
    m = game_env.module
    assert m.start_land_map("split_creek")
    assert [p.index for p in m.plots if p.blocked] == [2, 8, 14, 20, 26, 32]
    assert "plot-river" in game_env.elements["plot-2"].className and game_env.elements["plot-2"].disabled
    assert "plot-riverside" in game_env.elements["plot-1"].className
    far, bank = _grow(m, 0, 1), _grow(m, 1, 1)
    assert abs(bank / far - 1.2) < 1e-9
    assert m.active_plot_count() == 30


def test_clearing_upstream_slows_the_same_bank_downstream_until_replanted(game_env):
    m = game_env.module
    m.start_land_map("split_creek")
    game_env.tick(3)
    m.plots[7].clear()  # left bank, second row
    assert m.dried_out(13) and m.dried_out(31) and not m.dried_out(1) and not m.dried_out(9)
    assert abs(m.land_growth_multiplier(m.plots[13]) - 1.2 * 0.9) < 1e-9
    m.render()
    assert "plot-dried" in game_env.elements["plot-13"].className
    assert "drying out" in game_env.elements["plot-13"].getAttribute("aria-label")
    m.plots[7].replant()
    assert not m.dried_out(13)


def test_the_goal_records_a_best_and_leaving_turns_the_river_back_into_plots(game_env):
    m = game_env.module
    m.start_land_map("willow_run")
    assert "Willow Run" in game_env.elements["level-status"].innerText and not game_env.elements["level-box"].hidden
    for plot in m.plots:
        if not plot.blocked:
            plot.value = 500.0
    game_env.tick(1)
    assert m.land_run["done"] == 1
    assert json.loads(m.land_maps_json())["sets"][0]["done"] == 1
    m.on_leave_level()
    assert m.land_map is None and not any(p.blocked for p in m.plots) and game_env.elements["level-box"].hidden
    assert m.plots[1].state == m.PRESERVED


def test_save_round_trip_keeps_the_river_and_an_old_save_clears_it(game_env):
    m = game_env.module
    old = json.loads(json.dumps(m.get_state()))
    m.start_land_map("otter_bend")
    game_env.tick(5)
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["land_map"]["id"] == "otter_bend"
    m.load_state(old)
    assert m.land_map is None and not any(p.blocked for p in m.plots)
    m.load_state(saved)
    assert m.land_map == "otter_bend" and m.current_grid_size == "large"
    assert sum(p.blocked for p in m.plots) == 9 and m.land_run["ticks"] == 5
    m.load_state({**saved, "land_map": {"id": "nowhere"}})
    assert m.land_map is None


def test_reset_retries_the_map_and_changing_a_setting_leaves_it(game_env):
    m = game_env.module
    m.start_land_map("split_creek")
    m.reset_session()
    assert m.land_map == "split_creek" and m.plots[2].blocked
    m.reset_session(grid_size="large")
    assert m.land_map is None and not any(p.blocked for p in m.plots)
    m.start_land_map("split_creek")
    m.start_level("wren_hollow")
    assert m.land_map is None
