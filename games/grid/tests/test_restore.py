"""R4-PG-8: a restore sequence after an outage that damaged a plant."""
from .deck_helpers import body, press


def outage(game_env):
    state = game_env.state
    state.plant_counts["coal"] = 6
    state.emissions = 100000.0
    state.advance_round(rng=lambda: 0.0, age_rng=lambda: 1.0)
    assert state.last_event["type"] == "damage"
    game_env.module.render()


def test_order_matters_and_the_grant_pays_once(game_env):
    outage(game_env)
    state = game_env.state
    assert "restore-panel" in game_env.elements["deck-notices"].innerHTML
    funds = state.funds
    press(game_env, "restore-panel", "restore-pick", "factory")
    assert state.restore["step"] == 0 and "Not Factory yet" in body(game_env, "restore-panel")
    for place in ("hospital", "water", "homes", "factory"):
        press(game_env, "restore-panel", "restore-pick", place)
    assert state.restore == {} and state.funds == funds + 40
    assert "Every light is back" in body(game_env, "restore-panel")
    press(game_env, "restore-panel", "restore-pick", "hospital")
    assert state.funds == funds + 40 and game_env.module.book_get("count:restores") == 1


def test_it_saves_and_old_saves_have_no_outage(game_env):
    m = game_env.module
    assert "restore" not in m.get_state()
    outage(game_env)
    saved = m.get_state()
    assert saved["restore"] == {"round": 1, "step": 0}
    m.load_state(saved)
    assert m.state.restore["step"] == 0
    saved["restore"] = {"step": 99}
    m.load_state(saved)
    assert m.state.restore["step"] <= 3
