"""R4-PG-19: own-best bars for cost, emissions and rounds on each scenario."""
from .deck_helpers import body


def reach(game_env, plant, count):
    game_env.state.funds = 5000
    for _ in range(count):
        game_env.build(plant)
    game_env.module.after_action()


def test_bests_are_kept_as_the_lowest(game_env):
    m = game_env.module
    assert m.own_best("standard", "cost") is None
    reach(game_env, "hydro", 5)
    first = m.own_best("standard", "cost")
    assert first > 400 and m.own_best("standard", "rounds") == 1
    m.state = m.GridState()
    reach(game_env, "nuclear", 2)
    assert m.own_best("standard", "cost") == 400 and m.own_best("standard", "emissions") == 0
    m.render()
    text = body(game_env, "bests-panel")
    assert "best 400" in text and "Not reached yet" in text and "<progress" in text


def test_nothing_is_recorded_below_the_mark(game_env):
    game_env.build("nuclear")
    game_env.module.after_action()
    assert game_env.module.own_best("standard", "cost") is None
