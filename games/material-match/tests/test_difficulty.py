"""AN-17: the difficulty choice only changes the hint ladder."""

import json

import game as G


def call(**request):
    return json.loads(G.handle(json.dumps(request)))


def fresh(level):
    call(action="reset")
    return call(action="difficulty", level=level)


def teardown_function():
    call(action="difficulty", level="normal")


def levels(n):
    return [call(action="hint")["brief"]["hint_level"] for _ in range(n)]


def test_normal_is_unchanged_and_easy_opens_two_rungs():
    view = fresh("normal")
    assert view["difficulty"] == "normal" and view["brief"]["hint_top"] == 3
    assert levels(3) == [1, 2, 3]
    fresh("easy")
    brief = call(action="hint")["brief"]
    assert brief["hint_level"] == 2 and len(brief["hints"]) == 2


def test_hard_has_no_answer_step_and_hides_one_opened_earlier():
    fresh("hard")
    assert levels(2) == [1, 2]
    assert not call(action="hint")["ok"] and not call(action="useanswer")["ok"]
    fresh("normal")
    levels(3)
    brief = call(action="difficulty", level="hard")["brief"]
    assert brief["hint_level"] == 2 and len(brief["hints"]) == 2 and not call(action="useanswer")["ok"]


def test_the_choice_is_never_saved_and_a_bad_level_is_refused():
    fresh("easy")
    assert "difficulty" not in json.dumps(G.get_state())
    assert not call(action="difficulty", level="extreme")["ok"] and G.difficulty == "easy"
