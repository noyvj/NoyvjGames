"""R4-GR-9: the average bill and what it means for a lower-income household."""
from .deck_helpers import body


def test_a_clean_covered_grid_has_a_lower_bill_than_a_coal_or_short_one(game_env):
    m = game_env.module
    state = game_env.state
    short = m.household_bill(state)
    state.plant_counts["coal"] = 5
    coal = m.household_bill(state)
    state.plant_counts.update({"coal": 0, "wind": 9})
    state.cumulative_built["wind"] = 9
    clean = m.household_bill(state)
    assert clean < coal < short + 20 and clean < short


def test_the_panel_shows_both_households_and_says_it_is_made_up(game_env):
    game_env.module.render()
    text = body(game_env, "bill-panel")
    assert "lower-income" in text and "Made-up money" in text
    assert game_env.elements["bill-panel-summary"].innerText.startswith("Household bills: $")
