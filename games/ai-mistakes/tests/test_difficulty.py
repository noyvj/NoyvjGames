"""AN-17: the difficulty choice only changes the suggestion ladder."""

import json

import game as G


def call(**request):
    return json.loads(G.handle(json.dumps(request)))


def teardown_function():
    call(action="difficulty", level="normal")


def fresh(level):
    G.game.__init__()
    return call(action="difficulty", level=level)


def test_normal_is_unchanged():
    assert fresh("normal")["difficulty"] == "normal"
    assert [call(action="hint", rung=r)["case"]["rung"] for r in ("nudge", "hint", "answer")] == [1, 2, 3]


def test_easy_opens_the_nudge_and_the_hint_together():
    fresh("easy")
    case = call(action="hint", rung="nudge")["case"]
    assert case["rung"] == 2 and any(t["hinted"] for t in case["train"])
    assert call(action="hint", rung="answer")["case"]["rung"] == 3


def test_hard_has_no_answer_step_and_hides_one_opened_earlier():
    fresh("hard")
    call(action="hint", rung="nudge")
    call(action="hint", rung="hint")
    assert not call(action="hint", rung="answer")["ok"]
    assert not call(action="show_me")["ok"]
    fresh("normal")
    for rung in ("nudge", "hint", "answer"):
        call(action="hint", rung=rung)
    view = call(action="difficulty", level="hard")
    assert view["case"]["rung"] == 2 and not view["case"]["can_show"] and not call(action="show_me")["ok"]


def test_the_choice_is_never_saved_and_a_bad_level_is_refused():
    fresh("easy")
    assert "difficulty" not in json.dumps(G.get_state())
    assert not call(action="difficulty", level="extreme")["ok"] and G.difficulty == "easy"
