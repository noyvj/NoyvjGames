"""QI-55: every strategy note is checked by running the game, so a rules change that makes one wrong fails here."""

import json
from pathlib import Path

NOTES = json.loads((Path(__file__).resolve().parents[1] / "strategy.json").read_text(encoding="utf-8"))["notes"]


def _farm(env, funds=100_000):
    farm = env.module.FarmState()
    farm.funds = funds
    return farm


def check_pressure(env):
    farm = _farm(env)
    farm.herd_size = 10
    seen = []
    for _ in range(12):
        farm.advance_round()
        seen.append(farm.methane)
    assert seen == sorted(seen)
    for methane, lost in ((0, 0.0), (25, 0.25), (500, 0.8)):
        farm = _farm(env)
        farm.herd_size = 10
        farm.methane = methane
        assert abs(farm.pressure_fraction() - lost) < 1e-9
        assert abs(farm.income_breakdown()["total"] - 50 * farm.welfare_multiplier() * (1 - lost)) < 1e-6


def check_order(env):
    first, later = _farm(env), _farm(env)
    for farm in (first, later):
        for _ in range(10):
            farm.grow_herd()
    for _ in range(4):
        first.invest_decoupling("capture")
    for season in range(10):
        if season == 5:
            for _ in range(4):
                later.invest_decoupling("capture")
        first.advance_round()
        later.advance_round()
    assert first.methane < later.methane


def check_levers(env):
    farm = _farm(env)
    cuts = {}
    for measure in ("capture", "caps", "feed"):
        twin = _farm(env)
        before = twin.coupling_ratio()
        twin.invest_decoupling(measure)
        cuts[measure] = (round(before - twin.coupling_ratio(), 4), farm.decoupling_cost(measure), twin.welfare() - 50)
    assert cuts == {"capture": (0.1, 20, 0), "caps": (0.06, 20, 3), "feed": (0.04, 15, 5)}
    farm.decoupling_investment.update(feed=10, caps=10)
    assert abs(farm.welfare_multiplier() - 1.1) < 1e-9


def check_cost(env):
    farm = _farm(env)
    costs = []
    for _ in range(21):
        costs.append(farm.grow_herd_cost())
        farm.grow_herd()
    assert costs[:3] == [20, 22, 24] and costs[20] == 60
    assert env.module.HERD_INCOME_PER_UNIT == 5
    assert costs[0] / 5 == 4 and costs[20] / 5 == 12


def check_certify(env):
    farm = _farm(env)
    farm.herd_size = 5
    for _ in range(5):
        farm.invest_decoupling("capture")
    assert farm.coupling_ratio() <= 0.5 and not farm.poultry_unlocked()
    before = farm.certification_multiplier()
    for _ in range(4):
        farm.advance_round()
    assert not farm.certified
    farm.advance_round()
    assert farm.certified and farm.poultry_unlocked()
    assert abs(farm.certification_multiplier() - before - 0.1) < 1e-9


def check_pivot(env):
    farm = _farm(env)
    funds = farm.funds
    assert farm.invest_plant_pivot() and funds - farm.funds == 25
    assert abs(farm.plant_based_fraction() - 0.05) < 1e-9
    for _ in range(20):
        farm.invest_plant_pivot()
    assert farm.plant_based_fraction() == 0.6
    assert env.module.PLANT_BASED_EMISSIONS_MULTIPLIER == 0.05
    assert env.module.PLANT_BASED_INCOME_MULTIPLIER == 0.85


CHECKS = {name[len("check_"):]: function for name, function in globals().items() if name.startswith("check_")}


def test_every_note_has_a_check_and_every_check_a_note():
    assert [note["id"] for note in NOTES] == list(CHECKS)
    assert all(note["title"] and note["text"] for note in NOTES)


def test_pressure(game_env):
    check_pressure(game_env)


def test_order(game_env):
    check_order(game_env)


def test_levers(game_env):
    check_levers(game_env)


def test_cost(game_env):
    check_cost(game_env)


def test_certify(game_env):
    check_certify(game_env)


def test_pivot(game_env):
    check_pivot(game_env)
