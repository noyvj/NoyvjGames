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


def rungs(n):
    return [call(action="hint")["hint"]["rung"] for _ in range(n)]


def test_normal_is_unchanged_and_easy_opens_two_rungs():
    assert fresh("normal")["difficulty"] == "normal"
    assert rungs(3) == [1, 2, 3]
    fresh("easy")
    hint = call(action="hint")["hint"]
    assert hint["rung"] == 2 and hint["nudge"] and hint["hint"]


def test_hard_has_no_answer_step_and_hides_one_opened_earlier():
    fresh("hard")
    assert rungs(2) == [1, 2]
    assert not call(action="hint")["ok"] and not call(action="set_answer")["ok"]
    fresh("normal")
    rungs(3)
    view = call(action="difficulty", level="hard")
    assert view["hint"]["answer"] == "" and view["hint"]["max"] == 2 and not call(action="set_answer")["ok"]


def test_the_choice_is_never_saved_and_a_bad_level_is_refused():
    fresh("easy")
    assert "difficulty" not in json.dumps(G.get_state())
    assert not call(action="difficulty", level="extreme")["ok"] and G.difficulty == "easy"
