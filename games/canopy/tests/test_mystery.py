"""R4-PC-17: name the cause from soil, camera and water; wrong answers cost nothing."""
import json


def test_every_cause_has_its_own_set_of_clues(game_env):
    m = game_env.module
    signatures = [tuple(spec[1][s] for s in m.SAMPLES) for spec in m.CAUSES.values()]
    assert len(set(signatures)) == len(signatures) == 6
    for spec in m.CAUSES.values():
        assert all(spec[1][s] in m.CLUE_TEXT[s] for s in m.SAMPLES)
    assert {m.mystery_cause(n) for n in range(1, 60)} == set(m.CAUSES)


def test_solving_a_case_counts(game_env):
    m = game_env.module
    right = m.mystery_cause(1)
    assert m.mystery_answer(right) is False  # nothing checked yet
    assert m.mystery_check("soil") is True and m.mystery_check("soil") is False
    wrong = next(c for c in m.CAUSES if c != right)
    assert m.mystery_answer(wrong) is False and json.loads(m.mystery_json())["wrong"] == [wrong]
    assert m.mystery_answer(right) is True
    state = json.loads(m.mystery_json())
    assert state["solved"] and state["solved_total"] == 1 and state["causes_found"] == 1
    assert m.mystery_next() == 2 and json.loads(m.mystery_json())["solved"] is False
