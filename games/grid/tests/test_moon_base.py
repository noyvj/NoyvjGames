"""R4-PG-11: the Moon base scenario, lunar day and night rounds."""
import json
from pathlib import Path


def _moon(game_env):
    s = game_env.module.state
    assert s.apply_scenario("moon_base") is True
    return s


def test_the_night_length_is_the_nasa_synodic_day(game_env):
    facts = json.loads((Path(__file__).resolve().parent.parent / "data" / "moon_facts.json").read_text(encoding="utf-8"))
    values = [f["value"] for f in facts["facts"] if "synodic" in f["key"]]
    assert values and abs(values[0] - game_env.module.LUNAR_SYNODIC_DAYS) < 0.01


def test_only_moon_plants_can_be_built(game_env):
    m = game_env.module
    s = _moon(game_env)
    assert s.build_plant("coal") is False and s.build_plant("wind") is False
    assert s.build_plant("solar") is True
    assert s.plant_cost("nuclear") == 3 * m.PLANT_BASE_COST["nuclear"]
    assert "Moon" in s.new_build_blocker("geothermal") or "Unlock" in s.new_build_blocker("geothermal")
    assert s.works_blocker()


def test_day_and_night_output(game_env):
    m = game_env.module
    s = _moon(game_env)
    assert m.is_lunar_night(s, 1) is False and m.is_lunar_night(s, 2) is True
    assert m.moon_supply(s, False) == 40.0 and m.moon_supply(s, True) == 0.0
    s.funds = 1000
    s.build_plant("battery")
    s.build_plant("battery")
    assert m.moon_supply(s, True) == 30.0
    s.build_plant("battery")
    assert m.moon_supply(s, True) == 40.0  # never more than the solar that charged them


def test_building_for_each_night_lights_every_night(game_env):
    m = game_env.module
    s = _moon(game_env)
    for _ in range(12):
        for _ in range(10):
            if m.moon_supply(s, True) >= s.demand + 6:
                break
            kind = "battery" if s.battery_capacity() < s.plant_counts["solar"] * 10 else "solar"
            if not s.build_plant(kind):
                break
        s.advance_round()
    assert s.moon == {"nights": 6, "lit": 6}
    m.render()
    assert "Nights fully powered: 6 of 6" in game_env.elements["deck-notices"].innerHTML


def test_an_unbuilt_base_loses_the_nights_but_never_money(game_env):
    s = _moon(game_env)
    funds = s.funds
    for _ in range(4):
        s.advance_round()
    assert s.moon == {"nights": 2, "lit": 0} and s.funds > funds and s.demand == 30 + 4 * 3


def test_other_scenarios_are_unchanged_and_the_count_is_saved(game_env):
    m = game_env.module
    s = m.state
    assert not m.is_lunar_night(s, 2) and s.build_block_reason("coal") == "" and m.SCENARIO_ORDER[-1] == "moon_base"
    assert "moon" not in m.get_state()
    s = _moon(game_env)
    for _ in range(2):
        s.advance_round()
    saved = m.get_state()
    m.load_state(saved)
    assert m.state.scenario == "moon_base" and m.state.moon == {"nights": 1, "lit": 0}
