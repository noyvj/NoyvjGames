"""R4-PL: the More to do extras (robot crew, scrap station, strategy catalogue, pick-up note, Circular City)."""
import json
import sys
import types

import pytest


class _Storage:
    def __init__(self):
        self.data = {}

    def getItem(self, key):
        return self.data.get(key)

    def setItem(self, key, value):
        self.data[key] = value


@pytest.fixture(autouse=True)
def storage(game_env):
    fake = _Storage()
    sys.modules["js"].window = types.SimpleNamespace(localStorage=fake)
    return fake


def _state():
    import loop_more

    return json.loads(loop_more.more_state())


def test_robots_turn_up_with_units_and_level_as_cycles_pass(game_env):
    import loop_more

    assert _state()["crew"]["found"] == 0
    game_env.chain.invest_circularity("repair")
    assert _state()["crew"]["found"] == 1
    for _ in range(12):
        game_env.chain.advance_cycle()
        crew = _state()["crew"]
    tink = crew["stations"][0]["robots"][0]
    assert tink["level"] == 5 and tink["next"] == 0 and "pays for itself" in crew["stations"][0]["perk"]
    assert crew["stations"][1]["perk"] == ""
    assert not json.loads(loop_more.crew_assign("patch"))["ok"]
    game_env.chain.invest_many("repair", 2)
    _state()
    assert json.loads(loop_more.crew_assign("patch"))["ok"]
    assert [r["on"] for r in _state()["crew"]["stations"][0]["robots"]] == [False, True, False]


def test_the_crew_changes_no_numbers_and_a_broken_record_reads_as_empty(game_env, storage):
    game_env.chain.invest_circularity("reuse")
    before = game_env.module.get_state()
    storage.data["loop-more-v1"] = "[not json"
    assert _state()["crew"]["found"] == 1
    assert game_env.module.get_state() == before


def test_the_scrap_station_is_a_saved_look_with_the_same_rules(game_env):
    import loop_more

    assert "scrap_station" not in game_env.module.get_state()
    assert json.loads(loop_more.station_set(True))["ok"]
    saved = game_env.module.get_state()
    assert saved["scrap_station"] is True and _state()["station"] == {"on": True, "fresh": True}
    cost = game_env.chain.unit_cost("repair")
    loop_more.station_set(False)
    assert game_env.chain.unit_cost("repair") == cost and not game_env.chain.station
    game_env.module.load_state(saved)
    assert game_env.chain.station
    game_env.module.load_state({k: v for k, v in saved.items() if k != "scrap_station"})
    assert not game_env.chain.station


def test_docking_with_a_chain_under_way_files_it_first(game_env):
    import loop_more

    game_env.chain.invest_circularity("repair")
    game_env.chain.advance_cycle()
    assert json.loads(loop_more.station_set(True))["ok"]
    assert game_env.chain.station and game_env.chain.cycle_number == 1
    assert len(game_env.module.get_state()["past_chains"]) == 1
