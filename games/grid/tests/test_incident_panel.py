"""R4-PG-3: the Incident Files collection and its completion percent."""
from .deck_helpers import body


def test_a_first_disruption_opens_a_file_that_stays(game_env):
    m = game_env.module
    state = game_env.state
    state.plant_counts["coal"] = 3
    state.emissions = 1000.0
    state.advance_round(rng=lambda: 0.0, age_rng=lambda: 1.0)
    m.after_action()
    m.render()
    assert m.files_found() == ["brownout_coal"]
    text = body(game_env, "files-panel")
    assert "Brownout: Coal strain" in text and "What stops it" in text
    assert game_env.elements["files-panel-summary"].innerText == "Incident Files (1 of 16, 6%)"
    m.state = m.GridState()
    assert m.files_found() == ["brownout_coal"]


def test_boss_and_storm_rounds_have_files_too(game_env):
    m = game_env.module
    game_env.state.last_boss_message = "Boss round beaten: Heatwave! +150 funds."
    game_env.state.last_storm_message = "Storm Ana passed."
    assert set(m.files_found()) == {"storm", "boss_heatwave"}
