"""R4-PG-4: the island rescue scenario with its three stages and voices."""
from .deck_helpers import body, press, quiet_round


def test_starting_it_and_the_scenario_button_still_works(game_env):
    press(game_env, "island-panel", "island-start")
    state = game_env.state
    assert state.scenario == "island" and state.demand == 60 and state.funds == 450
    assert "vaccine fridge" in body(game_env, "island-panel")
    game_env.elements["scenario-toggle-button"].dispatch("click", None)
    assert state.scenario == "standard"


def test_all_three_stages_can_be_reached_with_clean_power(game_env):
    m = game_env.module
    press(game_env, "island-panel", "island-start")
    state = game_env.state
    for _ in range(25):
        if state.island_stage == 3:
            break
        for kind in ("battery", "solar", "wind", "solar"):
            if kind == "battery" and state.plant_counts["battery"]:
                continue
            if state.total_capacity() < max(40, state.demand):
                game_env.build(kind)
        quiet_round(state)
        m.after_action()
    assert state.island_stage == 3 and "nothing but sun" in m.island_ending(state)
    assert m.book_get("story:island") == 1
    saved = m.get_state()
    m.load_state(saved)
    assert m.state.island_stage == 3 and m.state.scenario == "island"


def test_starting_after_playing_gives_a_fresh_grid(game_env):
    game_env.build("coal")
    press(game_env, "island-panel", "island-start")
    assert game_env.state.scenario == "island" and game_env.state.plant_counts["coal"] == 0
