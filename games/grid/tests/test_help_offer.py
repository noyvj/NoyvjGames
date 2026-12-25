"""R4-PG-9: help is offered after three rough rounds and never forced."""
from .deck_helpers import quiet_round, send


def rough(game_env, rounds=3):
    for _ in range(rounds):
        quiet_round(game_env.state)
    game_env.module.render()
    return game_env.elements["deck-notices"].innerHTML


def test_offer_appears_after_three_rounds_and_a_good_round_resets_it(game_env):
    assert "Would you like help" not in rough(game_env, 2)
    assert "Would you like help" in rough(game_env, 1)
    game_env.state.plant_counts["nuclear"] = 5
    assert "Would you like help" not in rough(game_env, 1)


def test_easing_is_a_choice_and_hints_name_a_plant(game_env):
    rough(game_env)
    demand = game_env.state.demand
    send(game_env, "deck-notices", action="help-hint")
    assert "short of next round" in game_env.elements["deck-notices"].innerHTML and game_env.state.demand == demand
    rough(game_env)
    before = game_env.state.demand
    send(game_env, "deck-notices", action="help-ease")
    assert game_env.state.demand == before * 0.9 and game_env.state.help_eased
    saved = game_env.module.get_state()
    assert saved["help_eased"] is True
    assert game_env.module.make_code()[0] is None


def test_no_thanks_resets_and_challenges_only_hint(game_env):
    rough(game_env)
    send(game_env, "deck-notices", action="help-no")
    assert game_env.state.bad_rounds == 0 and game_env.state.help_eased is False
    game_env.state.challenge = next(iter(game_env.module.CHALLENGES))
    assert "Ease demand" not in rough(game_env)
