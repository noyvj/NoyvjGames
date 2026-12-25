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


def test_a_closed_chain_is_counted_once_under_each_strategy_it_matches(game_env):
    chain = game_env.chain
    chain.funds = 1000.0
    chain.invest_many("repair", 17)
    assert _state()["strategies"]["found"] == 0
    chain.note_loop_closed()
    for _ in range(3):
        got = _state()["strategies"]
    names = {s["name"]: s["count"] for s in got["list"] if s["count"]}
    assert names == {"Repair first": 1, "Home-grown": 1, "One trick": 1, "Sprint": 1}
    assert got["of"] == 12 and got["found"] == 4


def test_classify_recognises_trade_and_balance(game_env):
    import loop_crewrules as rules

    found = rules.classify(
        {"repair": 3, "reuse": 3, "recycle": 4}, {"repair": 9, "reuse": 12, "recycle": 20}, 41, (1, 1, 1), 14, 1, "reuse",
    )
    assert set(found) == {"trade_heavy", "balanced", "full_table", "slow_burn", "persuader", "specialist"}


def test_the_pick_up_note_is_for_returning_players(game_env, storage):
    import loop_more

    loop_more._last_visit.clear()
    assert json.loads(loop_more.pickup_note())["text"] == ""
    loop_more._last_visit.clear()
    storage.data["loop-more-v1"] = json.dumps({"stop": {"cycle": 7, "share": 30}})
    assert "cycle 7, 30% circular. Load your save" in json.loads(loop_more.pickup_note())["text"]
    game_env.chain.invest_circularity("repair")
    text = json.loads(loop_more.pickup_note())["text"]
    assert "Cheapest step toward 25% circular: one Repair Networks for 20 funds (you go from 6% to 12%)" in text
    _state()
    assert json.loads(storage.data["loop-more-v1"])["stop"] == {"cycle": 1, "share": 6}
    game_env.chain.funds = 0
    assert "advance a cycle" in loop_more.next_step(game_env.chain)


# One winning plan per district, in buying order.
CITY_PLANS = (
    [("repair", 10)], [("reuse", 13)], [("recycle", 10)], [("reuse", 13)], [("regional", 9)], [("recycle", 10)],
    [("trade", 13)], [("repair", 17)], [("recycle", 10), ("reuse", 1)], [("trade", 2), ("regional", 4), ("overseas", 2)],
)


def _play_district(index, plan):
    import loop_more

    loop_more.city_start(index)
    left = dict(plan)
    result = None
    for _ in range(8):
        for kind, _count in plan:
            while left[kind] and json.loads(loop_more.city_buy(kind))["ok"]:
                left[kind] -= 1
            if left[kind]:
                break
        result = json.loads(loop_more.city_advance())
    return result


def test_every_district_can_be_built_and_the_game_chain_is_untouched(game_env):
    import loop_more

    before = game_env.module.get_state()
    for index, plan in enumerate(CITY_PLANS):
        assert _play_district(index, plan)["ok"], index
    city = _state()["city"]
    assert city["built"] == city["of"] == 10 and city["run"]["over"] and city["run"]["won"]
    assert not json.loads(loop_more.city_advance())["ok"]
    loop_more.city_leave()
    assert _state()["city"]["run"] is None and game_env.module.get_state() == before


def test_an_idle_mission_falls_short_and_builds_nothing(game_env):
    import loop_more

    loop_more.city_start(0)
    assert not json.loads(loop_more.city_buy("recycle"))["ok"]
    results = [json.loads(loop_more.city_advance()) for _ in range(8)]
    assert not results[-1]["ok"] and _state()["city"]["built"] == 0
