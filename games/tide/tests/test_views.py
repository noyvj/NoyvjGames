"""The Desktop and phone views' Python side (tide_views.py): the harbour map's placement model and its save."""
import json


def data(game_env):
    return json.loads(game_env.module.view_data())


def test_placing_buys_one_adaptation_unit_at_the_usual_price(game_env):
    funds = game_env.state.funds
    cost = game_env.state.invest_cost("adaptation")
    assert game_env.module.view_place(2, "wetland") is True
    assert game_env.state.capacity["adaptation"] == 1
    assert game_env.state.funds == funds - cost
    assert data(game_env)["units"] == [[2, "wetland"]]


def test_a_unit_already_bought_is_placed_for_free(game_env):
    game_env.invest("adaptation")
    funds = game_env.state.funds
    assert data(game_env)["unplaced"] == 1
    assert game_env.module.view_place(0, "wall") is True
    assert game_env.state.funds == funds and game_env.state.capacity["adaptation"] == 1


def test_lifting_refunds_nothing_and_the_unit_can_go_elsewhere(game_env):
    game_env.module.view_place(1, "wall")
    funds = game_env.state.funds
    assert game_env.module.view_lift(1) is True
    assert game_env.state.funds == funds and data(game_env)["unplaced"] == 1
    assert game_env.module.view_place(7, "wetland") is True and game_env.state.funds == funds


def test_nothing_is_placed_without_funds_or_with_bad_values(game_env):
    game_env.state.funds = 0
    assert game_env.module.view_place(1, "wall") is False
    for stretch, kind in ((-1, "wall"), (8, "wall"), (1, "moat"), ("2", "wall")):
        assert game_env.module.view_place(stretch, kind) is False
    assert game_env.state.coast_units == []


def test_both_kinds_count_the_same(game_env):
    game_env.state.funds = 10**6
    for _ in range(3):
        game_env.module.view_place(3, "wetland")
    assert game_env.state.dampening_fraction() == 0.3


def test_the_map_survives_a_save_and_old_or_damaged_saves_load(game_env):
    game_env.module.view_place(4, "wall")
    saved = game_env.module.get_state()
    assert saved["coast_plan"] == [[4, "wall"]]
    old = dict(saved)
    del old["coast_plan"]
    assert game_env.module.load_state(old) is True and game_env.state.coast_units == []
    bad = dict(saved, coast_plan=[[9, "wall"], "x", [True, "wall"], [1, "moat"]])
    assert game_env.module.load_state(bad) is True and game_env.state.coast_units == []
    assert game_env.module.load_state(saved) is True and game_env.state.coast_units == [[4, "wall"]]


def test_a_new_game_writes_no_map_key(game_env):
    assert "coast_plan" not in game_env.module.get_state()


def test_history_names_what_was_bought_each_season(game_env):
    game_env.module.view_place(0, "wall")
    game_env.advance_season()
    game_env.invest("output")
    game_env.advance_season()
    rows = json.loads(game_env.module.view_history())
    assert [r["bought"] for r in rows] == [[0, 0, 1], [1, 0, 0]]
    assert [r["in_force"] for r in rows] == [[0, 0, 1], [1, 0, 1]]
    assert rows[0]["sea"] == rows[0]["rise"] == 5
    assert 'data-crosshair=' in game_env.module.view_graph("sea") and game_env.module.view_graph("nothing") == ""


def test_named_plans_save_load_compare_and_delete_without_spending(game_env):
    from tide_almanac import planner_plan

    store = {}
    module = game_env.module
    import sys
    views = sys.modules["tide_views"]
    views._read_local_storage_item = store.get
    views._write_local_storage_item = store.__setitem__
    planner_plan[0]["adaptation"] = 2
    funds = game_env.state.funds
    assert module.view_plan_save("  Walls   first ") == "Walls first"
    planner_plan[0]["adaptation"] = 0
    assert "Saved: Walls first" in module.view_plan_compare("Walls first")
    assert module.view_plan_load("Walls first") is True and planner_plan[0]["adaptation"] == 2
    assert game_env.state.funds == funds and game_env.state.season == 1
    assert module.view_plan_delete("Walls first") is True and json.loads(module.view_plan_names()) == []
    store["tide-plans-v1"] = '[{"name": 5}, "x", {"name": "a", "plan": [[1]]}]'
    assert json.loads(module.view_plan_names()) == []
    planner_plan[0]["adaptation"] = 0


def test_income_is_recorded_per_season_and_old_saves_load_without_it(game_env):
    module = game_env.module
    game_env.state.capacity["output"] = 2
    module.on_advance_season(None)
    row = json.loads(module.view_history())[-1]
    assert row["season"] == 1 and row["income"] > 0
    saved = module.get_state()
    assert saved["income_log"] == [[1, row["income"]]]
    del saved["income_log"]
    module.load_state(saved)
    assert json.loads(module.view_history())[-1]["income"] is None
