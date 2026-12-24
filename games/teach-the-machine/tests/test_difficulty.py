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


def test_normal_is_unchanged():
    view = fresh("normal")
    assert view["difficulty"] == "normal" and view["hint_ui"]["next"] == 1
    assert call(action="hint")["hint"]["rung"] == 1
    assert call(action="hint")["hint_ui"]["confirm"] is True
    assert not call(action="hint")["ok"]
    assert call(action="hint", confirm=True)["hint"]["answer"]


def test_easy_opens_the_nudge_and_the_hint_together():
    fresh("easy")
    view = call(action="hint")
    assert view["hint"]["rung"] == 2 and view["hint"]["nudge"] in view["say"] and view["hint"]["hint"] in view["say"]
    assert call(action="hint", confirm=True)["hint"]["rung"] == 3


def test_hard_has_no_answer_step_and_hides_one_opened_earlier():
    fresh("hard")
    call(action="hint")
    view = call(action="hint")
    assert view["hint"]["rung"] == 2 and view["hint_ui"]["next"] == 0 and not view["hint_ui"]["confirm"]
    assert not call(action="hint", confirm=True)["ok"] and not call(action="hint_apply")["ok"]
    fresh("normal")
    call(action="hint")
    call(action="hint")
    call(action="hint", confirm=True)
    view = call(action="difficulty", level="hard")
    assert view["hint"]["answer"] == "" and not view["hint"]["can_apply"] and not call(action="hint_apply")["ok"]


def test_the_choice_is_never_saved_and_a_bad_level_is_refused():
    fresh("easy")
    assert "difficulty" not in json.dumps(G.get_state())
    assert not call(action="difficulty", level="extreme")["ok"] and G.difficulty == "easy"
