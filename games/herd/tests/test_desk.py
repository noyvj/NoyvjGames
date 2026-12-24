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
