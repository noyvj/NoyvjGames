"""R4-GR-12: a beginner view that hides advanced rows until the first battery and renewable are built."""
from .deck_helpers import press, send


def notices(game_env):
    return game_env.elements["deck-notices"].innerHTML


def test_a_new_player_is_offered_it_and_it_is_off_until_chosen(game_env):
    game_env.module.render()
    assert "calm view" in notices(game_env)
    assert "calm-view" not in game_env.elements["game"].classList
    send(game_env, "deck-notices", action="calm-yes")
    assert "calm-view" in game_env.elements["game"].classList and "calm view shows" not in notices(game_env)


def test_it_lifts_after_a_renewable_and_a_battery_and_can_be_switched_off(game_env):
    press(game_env, "calm-panel", "calm-toggle")
    game_env.build("solar")
    assert "calm-view" in game_env.elements["game"].classList
    game_env.build("battery")
    assert "calm-view" not in game_env.elements["game"].classList
    press(game_env, "calm-panel", "calm-toggle")
    assert game_env.module.prefs["calm_view"] is False


def test_the_offer_can_be_declined_and_the_choice_is_not_in_saves(game_env):
    game_env.module.render()
    send(game_env, "deck-notices", action="calm-no")
    assert "calm view" not in notices(game_env)
    assert "calm_view" not in str(game_env.module.get_state())
