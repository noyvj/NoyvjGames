"""AN-17: the difficulty choice only changes the suggestion ladder."""

import json

import game as G


def call(**request):
    return json.loads(G.handle(json.dumps(request)))


def fresh(level):
    G.game.__init__()
    return call(action="difficulty", level=level)


def teardown_function():
    fresh("normal")


def test_normal_is_the_default_and_unchanged():
    view = fresh("normal")
    assert view["difficulty"] == "normal" and view["hint_top"] == 3
    assert [call(action="hint")["hint"]["rung"] for _ in range(3)] == [1, 2, 3]


def test_easy_opens_two_rungs_at_once():
    fresh("easy")
    hint = call(action="hint")["hint"]
    assert hint["rung"] == 2 and hint["nudge"] and hint["hint"]
    assert call(action="hint")["hint"]["answer"]


def test_hard_has_no_answer_step():
    fresh("hard")
    assert [call(action="hint")["hint"]["rung"] for _ in range(2)] == [1, 2]
    refused = call(action="hint")
    assert not refused["ok"] and refused["hint"]["answer"] is None and refused["hint_top"] == 2


def test_an_answer_opened_earlier_is_hidden_on_hard_but_still_counts():
    fresh("normal")
    for _ in range(3):
        call(action="hint")
    view = call(action="difficulty", level="hard")
    assert view["hint"]["answer"] is None and view["case"]["answer_shown"]
    assert call(action="difficulty", level="normal")["hint"]["answer"]


def test_the_choice_is_never_saved_and_a_bad_level_is_refused():
    fresh("easy")
    assert "difficulty" not in G.get_state()
    G.load_state({})
    assert G.difficulty == "easy"
    assert not call(action="difficulty", level="extreme")["ok"] and G.difficulty == "easy"
