"""QI-55: every strategy note is checked by running the game, so a rules change that makes one wrong fails here."""

import json
from pathlib import Path

NOTES = json.loads((Path(__file__).resolve().parents[1] / "strategy.json").read_text(encoding="utf-8"))["notes"]


def _chain(env, funds=None):
    chain = env.module.ChainState()
    if funds is not None:
        chain.funds = funds
    return chain


def check_per_unit(env):
    chain = _chain(env)
    price = {m: chain.unit_cost(m) / chain.supply_per_unit(m) for m in env.module.CIRCULARITY_INVESTMENTS}
    assert price["recycle"] == 6.0 and price["reuse"] == 6.25 and round(price["repair"], 1) == 6.7


def check_close(env):
    chain = _chain(env)
    assert chain.funds == 300 and chain.target == 50
    for _ in range(10):
        assert chain.invest_circularity("recycle")
    assert chain.funds == 0 and chain.is_loop_closed()
    chain.advance_cycle("")
    assert chain.total_extracted == 0


def check_damage(env):
    chain = _chain(env)
    seen = []
    for _ in range(10):
        chain.advance_cycle("")
        seen.append(chain.damage_fraction())
    assert seen == sorted(seen) and chain.total_extracted == 500
    assert chain.extraction_cost_multiplier() == 2.5
    before = chain.funds
    chain.advance_cycle("")
    assert chain.funds == before
    for _ in range(10):
        chain.funds = 10_000
        chain.invest_circularity("recycle")
    chain.advance_cycle("")
    assert chain.damage_fraction() == 1.0  # closing the loop does not heal it


def check_surplus(env):
    closed, bigger = _chain(env, 1000), _chain(env, 1000)
    for chain, count in ((closed, 10), (bigger, 11)):
        for _ in range(count):
            chain.invest_circularity("recycle")
    assert closed.funds - bigger.funds == 30
    gains = []
    for chain in (closed, bigger):
        before = chain.funds
        chain.advance_cycle("")
        gains.append(chain.funds - before)
    assert gains[1] - gains[0] == 15


def check_streak(env):
    chain = _chain(env, 10_000)
    for _ in range(10):
        chain.invest_circularity("recycle")
    gains = []
    for _ in range(12):
        chain.advance_cycle("")
        gains.append(chain.last_combo_gain)
    assert gains == [0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 27, 27]
    chain.circularity_investment["recycle"] = 0
    chain.advance_cycle("")
    assert chain.closed_loop_streak == 0


def check_culture(env):
    chain = _chain(env, 10_000)
    needs, costs = [chain.material_need()], []
    while True:
        cost = chain.culture_cost()
        if not chain.invest_culture():
            break
        costs.append(cost)
        needs.append(chain.material_need())
    assert costs == [40, 80, 120, 160, 200]
    assert [round(a - b, 6) for a, b in zip(needs, needs[1:])] == [2.0] * 5  # 4% of 50 each


CHECKS = {name[len("check_"):]: function for name, function in globals().items() if name.startswith("check_")}


def test_every_note_has_a_check_and_every_check_a_note():
    assert [note["id"] for note in NOTES] == list(CHECKS)
    assert all(note["title"] and note["text"] for note in NOTES)


def test_per_unit(game_env):
    check_per_unit(game_env)


def test_close(game_env):
    check_close(game_env)


def test_damage(game_env):
    check_damage(game_env)


def test_surplus(game_env):
    check_surplus(game_env)


def test_streak(game_env):
    check_streak(game_env)


def test_culture(game_env):
    check_culture(game_env)
