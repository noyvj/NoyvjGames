"""R4-GR-8: community solar is bought in tiny steps and trickles in."""
from .deck_helpers import press, quiet_round


def test_sets_trickle_in_and_count_as_clean_capacity(game_env):
    state = game_env.state
    for _ in range(3):
        press(game_env, "community-panel", "community-buy")
    assert state.funds == 440 and state.total_capacity() == 0 and state.community_waiting() == 6
    quiet_round(state)
    assert state.community_online == 4 and state.total_capacity() == 4 and state.fossil_share() == 0.0
    quiet_round(state)
    assert state.community_online == 6 and state.community_waiting() == 0


def test_saved_only_when_used(game_env):
    m = game_env.module
    assert "community_sets" not in m.get_state()
    m.state.buy_community_solar()
    quiet_round(m.state)
    m.load_state(m.get_state())
    assert (m.state.community_sets, m.state.community_online) == (1, 2)
