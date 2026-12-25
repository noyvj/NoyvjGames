"""QI-55: every strategy note is checked by running the game, so a rules change that makes one wrong fails here."""

import json
from pathlib import Path

NOTES = json.loads((Path(__file__).resolve().parents[1] / "strategy.json").read_text(encoding="utf-8"))["notes"]


def _world(env, name="Earth", **values):
    state = env.module.planet_state[name]
    state.update(values)
    return state


def _run(env, ticks):
    for _ in range(ticks):
        env.module.tick()


def check_recycler(env):
    earth = _world(env, generator_count=4, recycler_count=2, ecology_health=60.0)
    _run(env, 100)
    assert abs(earth["ecology_health"] - 60.0) < 0.01
    earth["generator_count"] = 5
    _run(env, 100)
    assert earth["ecology_health"] < 60.0


def check_low(env):
    game = env.module
    for ecology, share in ((50.0, 1.0), (9.0, 0.75), (0.0, 0.0)):
        _world(env, ecology_health=ecology)
        assert game.production_multiplier("Earth") == share
    before = _world(env)["resource_count"]
    game.on_earth_click(None)
    assert _world(env)["resource_count"] > before


def check_cost(env):
    game = env.module
    costs = []
    for count in range(10):
        _world(env, generator_count=count, recycler_count=count)
        costs.append(game.generator_cost("Earth"))
    assert costs[0] == 10 and costs[9] == 36
    assert all(1.05 < b / a < 1.25 for a, b in zip(costs, costs[1:]))
    cfg = game.PLANETS["Earth"]
    assert cfg["generator_cost_growth"] == cfg["recycler_cost_growth"] == 1.15


def check_governor(env):
    game = env.module
    for name in ("Earth", "Mars"):
        _world(env, name, resource_count=10_000.0)
    assert game.current_planet == "Earth"
    for _ in range(4):
        game.governor_step()
    bought = {name: _world(env, name)["generator_count"] + _world(env, name)["recycler_count"] for name in ("Earth", "Mars")}
    assert bought["Earth"] == 0 and bought["Mars"] > 0


def check_terraform(env):
    game = env.module
    _world(env, ecology_health=100.0)
    assert game.terraform_rate("Earth") == 0
    _world(env, recycler_count=1)
    full = game.terraform_rate("Earth")
    _world(env, ecology_health=50.0)
    assert full == 2 * game.terraform_rate("Earth") > 0
    _world(env, ecology_health=49.0)
    assert game.terraform_rate("Earth") == 0


def check_trade(env):
    game = env.module
    _world(env, "Earth", trade_routes={"Mars": 1})
    mars = _world(env, "Mars", ecology_health=40.0)
    _run(env, 100)  # ten seconds
    assert abs(mars["ecology_health"] - 45.0) < 0.01
    assert game.PLANETS["Mars"]["recycler_restore_per_sec"] == 4 * game.TRADE_ROUTE_RESTORE_PER_SEC


CHECKS = {name[len("check_"):]: function for name, function in globals().items() if name.startswith("check_")}


def test_every_note_has_a_check_and_every_check_a_note():
    assert [note["id"] for note in NOTES] == list(CHECKS)
    assert all(note["title"] and note["text"] for note in NOTES)


def test_recycler(game_env):
    check_recycler(game_env)


def test_low(game_env):
    check_low(game_env)


def test_cost(game_env):
    check_cost(game_env)


def test_governor(game_env):
    check_governor(game_env)


def test_terraform(game_env):
    check_terraform(game_env)


def test_trade(game_env):
    check_trade(game_env)
