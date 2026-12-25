"""R4-PG-13: a priority list for shortages with the consequences in plain words."""
from .deck_helpers import body, press


def test_the_order_decides_who_goes_without_and_is_saved(game_env):
    m = game_env.module
    lines = m.consequences(m.DEFAULT_ORDER, 40, 100)
    assert lines[0] == "Hospital: fully powered." and lines[-1].startswith("Factory: no power.")
    press(game_env, "priority-panel", "priority-up", "3")
    assert game_env.state.shortage_order == ["hospital", "school", "factory", "homes"]
    text = body(game_env, "priority-panel")
    assert "Homes: 20% powered" not in text and "Right now capacity is 0 of 100" in text
    saved = m.get_state()
    assert saved["shortage_order"][2] == "factory"
    saved["shortage_order"] = ["hospital", "hospital"]
    m.load_state(saved)
    assert m.state.shortage_order == list(m.DEFAULT_ORDER)


def test_a_shortage_puts_a_line_on_the_page_and_changes_nothing(game_env):
    state = game_env.state
    game_env.advance_round()
    game_env.module.render()
    assert "See who goes without" in game_env.elements["deck-notices"].innerHTML
    funds = state.funds
    press(game_env, "priority-panel", "priority-up", "1")
    assert state.funds == funds
