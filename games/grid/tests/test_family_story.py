"""R4-PG-28: a family's winter in six chapters with saved choices and three endings."""
import itertools

from .deck_helpers import body, press


def test_all_three_endings_are_reachable(game_env):
    m = game_env.module
    found = {m.family_ending(list(c)) for c in itertools.product(range(3), repeat=len(m.CHAPTERS))}
    assert found == {0, 1, 2}


def test_chapters_arrive_every_three_rounds_and_choices_save(game_env):
    m = game_env.module
    state = game_env.state
    assert m.chapter_due(state) is None
    state.round_number = 3
    funds = state.funds
    press(game_env, "family-panel", "family-choose", "0")
    assert state.family == [0] and state.funds == funds and "Jumpers" in body(game_env, "family-panel")
    assert m.chapter_due(state) is None
    state.round_number = 18
    m.render()
    assert "family has news" in game_env.elements["deck-notices"].innerHTML
    saved = m.get_state()
    for _ in range(5):
        press(game_env, "family-panel", "family-choose", "1")
    assert "Ending:" in body(game_env, "family-panel") and m.family_ending(m.state.family) is not None
    saved["family"] = [0, 9]
    m.load_state(saved)
    assert m.state.family == [0]
