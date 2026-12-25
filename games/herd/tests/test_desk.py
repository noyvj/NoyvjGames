"""R4-HEPC: the read-only Desktop snapshots in herd_desk.py."""

import json


def test_the_paddock_snapshot_matches_the_real_purchase(game_env):
    game = game_env.module
    game.farm.funds = 500
    data = json.loads(game.desk_paddocks())
    capture = next(lever for lever in data["levers"] if lever["key"] == "capture")
    assert capture["count"] == 0 and capture["cost"] == game.farm.decoupling_cost("capture")
    assert game.farm.funds == 500 and game.farm.decoupling_investment["capture"] == 0  # looking changes nothing
    game.farm.invest_decoupling("capture")
    assert capture["methane"] == game.farm.methane_this_round()
    assert capture["income"] == game.farm.income_breakdown()["total"]


def test_every_paddock_names_a_real_button(game_env):
    for lever in json.loads(game_env.module.desk_paddocks())["levers"]:
        assert lever["button"] in game_env.elements


def test_gauge_cards_cover_five_rounds_and_name_what_moved_them(game_env):
    game = game_env.module
    game.farm.funds = 2000
    for _ in range(7):
        game.farm.grow_herd()
        game.farm.advance_round()
    herd = json.loads(game.desk_gauge("herd"))
    assert len(herd["lines"]) == 5 and herd["lines"][-1].startswith(f"Round {game.farm.round_number} (now): 7")
    assert "Grow Herd" in herd["why"]
    assert "herd size" in json.loads(game.desk_gauge("methane"))["why"]
    game.farm.invest_decoupling("capture")
    assert "Capture Systems" in json.loads(game.desk_gauge("coupling"))["why"]
    for key in ("funds", "pressure", "score"):
        assert json.loads(game.desk_gauge(key))["why"].startswith("Moved it most: ")
    assert game.desk_gauge("nonsense") is None


def test_gauge_cards_cope_with_rounds_an_old_save_never_recorded(game_env):
    game = game_env.module
    game.farm.advance_round()
    game.farm.round_records[0] = None
    assert len(json.loads(game.desk_gauge("funds"))["lines"]) == 1


def test_the_unchecked_farm_is_recorded_round_by_round_and_survives_a_save(game_env):
    game = game_env.module
    game.farm.funds = 500
    game.farm.grow_herd()
    for _ in range(3):
        game.farm.advance_round()
    rows = json.loads(game.desk_baseline())["rows"]
    assert [row["methane"] for row in rows] == [0, 1, 2, 3]
    state = game.get_state()
    assert len(state["baseline_records"]) == 4
    game.load_state(state)
    assert json.loads(game.desk_baseline())["rows"] == rows


def test_an_old_save_only_knows_the_unchecked_farm_from_now_on(game_env):
    game = game_env.module
    game.farm.advance_round()
    state = game.get_state()
    del state["baseline_records"]
    state.pop("baseline_records", None)
    game.load_state(state)
    assert len(json.loads(game.desk_baseline())["rows"]) == 1


def test_a_blind_run_gives_nothing_away(game_env):
    game = game_env.module
    game.farm.blind_run = True
    assert json.loads(game.desk_baseline()) == {"hidden": True, "rows": []}


def test_planning_touches_nothing_and_committing_buys_only_this_round(game_env):
    game = game_env.module
    game.farm.funds = 500
    columns = json.dumps([{"herd": 2, "capture": 1}, {"herd": 1}, {"nonsense": 3}])
    plan = json.loads(game.desk_plan(columns))
    assert len(plan["plan"]) == 4 and plan["cost"] > 0 and plan["plan"][-1] > 0
    assert game.farm.herd_size == 0 and game.farm.funds == 500
    assert game.desk_commit(columns) == 3
    assert game.farm.herd_size == 2 and game.farm.decoupling_investment["capture"] == 1
    assert game.farm.funds == 500 - plan["cost"]
    assert json.loads(game.desk_plan("not json"))["cost"] == 0


def test_the_history_table_lists_purchases_and_replays_their_round(game_env):
    game = game_env.module
    game.farm.funds = 500
    game.farm.grow_herd()
    game.farm.advance_round()
    game.farm.invest_decoupling("feed")
    rows = json.loads(game.desk_history())
    assert [(r["round"], r["what"]) for r in rows if r["type"] == "Lever"] == [(1, "Grow Herd"), (2, "Feed Additives")]
    past = json.loads(game.desk_replay(1))
    assert past["text"].startswith("After round 1: herd 1") and game.replay_index == 1
    live = json.loads(game.desk_replay(2))
    assert "still being played" in live["text"] and live["markers"] == ["Bought Feed Additives"]
