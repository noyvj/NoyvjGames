"""R4-GR-5: residents voice different views on a new plant and you pick a compensation option."""
from .deck_helpers import body, press


def test_off_by_default(game_env):
    game_env.build("coal")
    assert game_env.state.consult_pending == "" and "consult_on" not in game_env.module.get_state()


def test_first_build_of_a_type_asks_and_answering_moves_support(game_env):
    m = game_env.module
    press(game_env, "consult-panel", "consult-toggle")
    game_env.build("wind")
    state = game_env.state
    assert m.consult_waiting(state) == "wind"
    text = body(game_env, "consult-panel")
    assert "night nurse" in text and "birdwatcher" in text
    funds = state.funds
    press(game_env, "consult-panel", "consult-answer", "design")  # answers wind's main worry
    assert state.funds == funds - 40 and state.community_support == 60 + 8 + 6
    assert state.consult_log == {"wind": "design"} and m.consult_waiting(state) == ""
    game_env.build("wind")
    assert m.consult_waiting(state) == ""


def test_high_support_adds_revenue_and_low_support_costs_nothing(game_env):
    m = game_env.module
    state = game_env.state
    state.consult_on = True
    state.community_support = 10
    assert m.community_tariff(state, 100, 100) == 1.0
    state.community_support = 80
    assert m.community_tariff(state, 100, 100) == 1.03


def test_undo_drops_the_question_and_saves_load(game_env):
    m = game_env.module
    state = game_env.state
    state.consult_on = True
    game_env.build("solar")
    state.undo_last_build()
    assert m.consult_waiting(state) == ""
    game_env.build("solar")
    saved = m.get_state()
    saved["community_support"] = "lots"
    saved["consult_log"] = {"coal": "bribes", "gas": "jobs"}
    m.load_state(saved)
    assert m.state.community_support == 0 or m.state.community_support == 60
    assert m.state.consult_log == {"gas": "jobs"} and m.consult_waiting(m.state) == "solar"
