"""R4-GR-11: retiring a plant can leave a small recurring clean-up cost (opt-in)."""
from .deck_helpers import press, quiet_round


def test_off_by_default(game_env):
    game_env.build("gas")
    game_env.state.retire_plant("gas")
    assert game_env.state.legacy_lines == [] and "legacy_on" not in game_env.module.get_state()


def test_a_retired_plant_costs_for_a_few_rounds_then_stops(game_env):
    m = game_env.module
    press(game_env, "legacy-panel", "legacy-toggle")
    game_env.build("gas")
    state = game_env.state
    state.retire_plant("gas")
    for left in (2, 1, 0):
        quiet_round(state)
        assert state.last_round_recap["upkeep"] == 1
        assert sum(line["left"] for line in state.legacy_lines) == left
    saved = m.get_state()
    assert "legacy_lines" not in saved and saved["legacy_on"] is True
    saved["legacy_lines"] = [{"plant": "coal", "left": 99}, {"plant": "moon", "left": 2}, 7]
    m.load_state(saved)
    assert m.state.legacy_lines == [{"plant": "coal", "left": 5}]
