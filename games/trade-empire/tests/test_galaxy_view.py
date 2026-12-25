"""R4-PE-6: the data the low-poly galaxy view draws (the drawing itself is checked in a browser)."""

import json


def test_the_galaxy_data_reads_the_game_and_changes_nothing(game_env):
    m = game_env.module
    before = m.get_state()
    data = json.loads(m.te_do("galaxy"))
    assert [c["id"] for c in data["colonies"]] == m.active_colony_ids()
    assert data["ships"] == [] and data["lanes"]
    assert m.get_state() == before
    game_env.load("1")
    game_env.depart("ferrum", "1")
    game_env.tick(2)
    flight = json.loads(m.te_do("galaxy"))["ships"][0]
    assert flight["from"] == "aurum" and flight["to"] == "ferrum" and 0 < flight["t"] < 1
