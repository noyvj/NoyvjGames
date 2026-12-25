"""R4-PG-26: kW, MW and GW puzzles with a small, capped bonus."""
from .deck_helpers import body, press


def right(game_env):
    m = game_env.module
    _text, answer, _unit, choices = m.question(m.solved_count())
    press(game_env, "units-panel", "units-pick", str(choices.index(answer)))


def test_questions_are_exact_and_fixed(game_env):
    m = game_env.module
    for index in range(60):
        text, answer, unit, choices = m.question(index)
        assert text.startswith("How many") and choices.count(answer) == 1 and len(set(choices)) == 3
        assert m.question(index) == (text, answer, unit, choices)


def test_three_a_round_pay_and_all_count(game_env):
    m = game_env.module
    funds = game_env.state.funds
    for _ in range(4):
        right(game_env)
    assert m.solved_count() == 4 and game_env.state.funds == funds + 15
    assert "no more bonus" in body(game_env, "units-panel")
    assert m.make_code()[0] is None
    game_env.state.round_number += 1
    right(game_env)
    assert game_env.state.funds == funds + 20


def test_a_wrong_answer_costs_nothing(game_env):
    m = game_env.module
    funds = game_env.state.funds
    _text, answer, _unit, choices = m.question(0)
    wrong = next(i for i, c in enumerate(choices) if c != answer)
    press(game_env, "units-panel", "units-pick", str(wrong))
    assert m.solved_count() == 0 and game_env.state.funds == funds and "try again" in body(game_env, "units-panel")
