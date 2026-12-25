"""QI-55: every strategy note is checked by running the game, so a rules change that makes one wrong fails here."""

import json
from pathlib import Path

NOTES = json.loads((Path(__file__).resolve().parents[1] / "strategy.json").read_text(encoding="utf-8"))["notes"]
NEVER = {"rng": lambda: 1.0, "age_rng": lambda: 1.0}  # no disruption, no breakdown


def _grid(env, funds=10_000, **plants):
    state = env.module.GridState()
    state.funds = funds
    for plant, count in plants.items():
        for _ in range(count):
            assert state.build_plant(plant)
    return state


def check_spare(env):
    just, extra = _grid(env, coal=5), _grid(env, coal=10)
    for state in (just, extra):
        state.funds = 0
        state.advance_round(**NEVER)
    assert just.funds == extra.funds == 200
    assert just.demand == 110


def check_price(env):
    game = env.module
    per_unit = {t: game.PLANT_BASE_COST[t] / game.PLANT_CAPACITY[t] for t in game.GENERATION_TYPES}
    assert sorted(per_unit, key=per_unit.get) == ["nuclear", "coal", "gas", "hydro", "wind", "solar"]
    assert [round(per_unit[t], 1) for t in ("nuclear", "coal", "gas", "hydro", "wind", "solar")] == [2, 2.5, 2.7, 3.8, 5.8, 8]
    state = _grid(env, nuclear=3)
    assert state.plant_cost("nuclear") == 200 and state.emissions_this_round() == 0


def check_learning(env):
    state = _grid(env, funds=100_000)
    first = state.plant_cost("solar")
    assert state.build_plant("solar")
    assert abs(state.plant_cost("solar") - first * 0.95) < 1e-9
    assert state.retire_plant("solar")
    assert abs(state.plant_cost("solar") - first * 0.95) < 1e-9
    for _ in range(40):
        state.build_plant("solar")
    assert abs(state.plant_cost("solar") - first * 0.4) < 1e-9


def check_meter(env):
    game = env.module
    state = _grid(env, coal=1, gas=1)
    state.advance_round(**NEVER)
    assert state.emissions == 20 * 3 + 15 * 1.5
    assert state.retire_plant("coal") and state.retire_plant("gas")
    state.advance_round(**NEVER)
    assert state.emissions == 82.5
    state.emissions = 400
    assert state.disruption_probability() == 0.2
    state.emissions = 9000
    assert state.disruption_probability() == 0.9
    state.emissions = 1500
    assert state.disruption_severity() >= game.DAMAGE_SEVERITY_THRESHOLD


def check_wear(env):
    state = _grid(env, coal=1)
    state.advance_round(**NEVER)
    assert state.plant_age["coal"] == 1
    for age, chance in ((8, 0.0), (9, 0.03), (13, 0.15), (100, 0.6)):
        state.plant_age["coal"] = age
        assert abs(state.aging_breakdown_probability() - chance) < 1e-9
    state.plant_age["coal"] = 10
    assert state.maintenance_cost("coal") == 50 / 4
    assert state.maintain_plant("coal") and state.plant_age["coal"] == 4


def check_battery(env):
    state = _grid(env, coal=7, battery=1)
    assert state.total_capacity() == 140
    state.set_arbitrage_mode("charge")
    state.advance_round(**NEVER)
    assert state.stored_energy > 0
    state.demand = 1000
    state.set_arbitrage_mode("discharge")
    state.advance_round(**NEVER)
    assert state.last_arbitrage["revenue"] == state.last_arbitrage["units"] * state.revenue_per_unit * 1.5
    windy = _grid(env, wind=5, battery=1)
    windy.weather_variability_enabled = True
    assert windy.effective_capacity_for_revenue(lambda: 0.0) > _weather_output(env, wind=5)


def _weather_output(env, **plants):
    state = _grid(env, **plants)
    state.weather_variability_enabled = True
    return state.effective_capacity_for_revenue(lambda: 0.0)


def check_score(env):
    state = _grid(env, coal=1)
    state.advance_round(**NEVER)
    state.retire_plant("coal")
    state.build_plant("nuclear")
    state.advance_round(**NEVER)
    assert state.score() == 50


def check_demand(env):
    state = _grid(env)
    assert state.demand_response_cost() == 150
    assert state.invest_demand_response()
    assert abs(state.demand_response_cost() - 150 * 1.35) < 1e-9
    assert state.demand_growth_this_round() == 8.5
    for _ in range(8):
        state.invest_demand_response()
    assert state.demand_growth_this_round() == 3


CHECKS = {name[len("check_"):]: function for name, function in globals().items() if name.startswith("check_")}


def test_every_note_has_a_check_and_every_check_a_note():
    assert [note["id"] for note in NOTES] == list(CHECKS)
    assert all(note["title"] and note["text"] for note in NOTES)


def test_spare(game_env):
    check_spare(game_env)


def test_price(game_env):
    check_price(game_env)


def test_learning(game_env):
    check_learning(game_env)


def test_meter(game_env):
    check_meter(game_env)


def test_wear(game_env):
    check_wear(game_env)


def test_battery(game_env):
    check_battery(game_env)


def test_score(game_env):
    check_score(game_env)


def test_demand(game_env):
    check_demand(game_env)
