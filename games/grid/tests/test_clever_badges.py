"""R4-PG-6: thrifty and neat finishes earn badges; both pars are reachable in every scenario."""
import pytest

from .deck_helpers import body, quiet_round


def play_neatly(game_env):
    """Build nuclear only when short, drop fossil once it is not needed, and wait out the rounds."""
    state = game_env.state
    while state.round_number < 20:
        if state.total_capacity() < state.demand + state.demand_growth_this_round():
            top_up = state.scenario == "electrified" and state.plant_counts["nuclear"] >= 3  # 340 needs no 4th reactor
            state.build_plant("hydro" if top_up else "nuclear")
        for plant in ("coal", "gas"):
            while state.plant_counts[plant] and state.total_capacity() - 20 >= state.demand:
                state.retire_plant(plant)
        for plant in ("nuclear",):
            if state.plant_counts[plant] and state.plant_age[plant] > 6:
                state.maintain_plant(plant)
        quiet_round(state)


@pytest.mark.parametrize("scenario", ["standard", "coal_legacy", "greenfield", "emergency", "electrified"])
def test_both_badges_can_be_earned(game_env, scenario):
    m = game_env.module
    game_env.state.apply_scenario(scenario)
    play_neatly(game_env)
    state = game_env.state
    assert m.finished(state), (state.total_capacity(), state.demand, state.fossil_share())
    while state.total_capacity() > state.demand * 1.1 and state.plant_counts["coal"]:
        state.retire_plant("coal")
    assert m.earned_now(state) == ["thrifty", "neat"], (state.lifetime_build_spend, state.total_capacity(), state.demand)
    m.after_action()
    m.render()
    assert m.book_get(f"badge:neat:{scenario}") == 1 and "Neat plan" in body(game_env, "badges-panel")


def test_no_badge_before_round_twenty_or_when_dirty(game_env):
    state = game_env.state
    assert game_env.module.earned_now(state) == []
    state.round_number, state.demand = 25, 10
    state.plant_counts["coal"] = 1
    assert game_env.module.earned_now(state) == []
