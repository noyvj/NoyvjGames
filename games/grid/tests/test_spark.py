"""R4-PG-16: Spark the silent droid."""
from .deck_helpers import press


def notices(game_env):
    return game_env.elements["deck-notices"].innerHTML


def test_its_lights_follow_the_grid_and_have_text(game_env):
    m = game_env.module
    state = game_env.state
    assert m.spark_mood(state) == "straining"
    state.plant_counts["wind"] = 12
    assert m.spark_mood(state) == "delighted"
    state.plant_counts["coal"] = 9
    assert m.spark_mood(state) == "content"
    state.round_number, state.last_event = 3, {"type": "brownout", "revenue_loss": 5.0, "severity": 0.2}
    assert m.spark_mood(state) == "worried"
    m.render()
    assert 'aria-label="Spark flashes red' in notices(game_env)


def test_it_can_be_switched_off(game_env):
    press(game_env, "looks-panel", "spark-toggle")
    assert "spark" not in notices(game_env)
    press(game_env, "looks-panel", "spark-toggle")
    assert "spark" in notices(game_env)
