"""The JSON the page's own scripts draw with (grid_viewdata.py): it reads the grid and never changes it."""
import json


def _data(env):
    env.module.render()
    return json.loads(env.elements["grid-view-data"].textContent)


def test_view_data_lists_every_plant_and_does_not_change_the_grid(game_env):
    env = game_env
    env.build("solar")
    built = dict(env.state.cumulative_built)
    data = _data(env)
    assert [p["type"] for p in data["plants"]] == ["coal", "gas", "nuclear", "solar", "wind", "hydro", "battery"]
    solar = data["plants"][3]
    assert solar["count"] == 1 and solar["next_cost"] < solar["cost"] < solar["base_cost"]
    assert data["plants"][0]["next_cost"] == data["plants"][0]["cost"]
    assert env.state.cumulative_built == built
    assert data["demand"] == env.state.demand and data["capacity"] == env.state.total_capacity()


def test_view_data_series_lines_up_demand_with_supply(game_env):
    env = game_env
    assert _data(env)["rounds"] == []
    env.build("coal")
    env.advance_round()
    env.build("coal")
    env.advance_round()
    rows = _data(env)["rounds"]
    assert [r["round"] for r in rows] == [1, 2]
    assert rows[0]["demand"] == 100 and rows[1]["demand"] == 110
    assert rows[0]["supply"] <= rows[1]["supply"]


def test_last_run_mix_is_none_without_a_finished_run(game_env):
    assert _data(game_env)["last_run_mix"] is None


def test_last_run_mix_reads_the_final_mix_and_old_records_fall_back_to_builds(game_env):
    m = game_env.module
    m.career["history"] = [{"mix": {"coal": 0, "solar": 2}, "built": {"coal": 3, "solar": 2}, "rounds": 9}]
    assert _data(game_env)["last_run_mix"]["shares"]["solar"] == 1.0
    m.career["history"] = [{"built": {"coal": 1}, "rounds": 9}]
    mix = _data(game_env)["last_run_mix"]
    assert mix["built_only"] and mix["shares"]["coal"] == 1.0


def test_a_career_record_keeps_its_mix_and_an_old_one_loads_without(game_env):
    import grid_career_data
    import grid_runs

    game_env.build("solar")
    record = grid_runs.run_record(0, "F")
    assert grid_career_data._validate_run_record(record)["mix"]["solar"] == 1
    record.pop("mix")
    assert "mix" not in grid_career_data._validate_run_record(record)
