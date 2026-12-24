"""AN-17: the difficulty choice only changes the suggestion ladder."""

import json

import game as G
import levels


def call(**request):
    return json.loads(G.handle(json.dumps(request)))


def fresh(level):
    G.game.__init__()
    return call(action="difficulty", level=level)


def teardown_function():
    fresh("normal")


def rungs(n):
    return [call(action="hint")["hint"]["rung"] for _ in range(n)]


def test_normal_is_unchanged():
    assert fresh("normal")["difficulty"] == "normal"
    assert rungs(3) == [1, 2, 3]


def test_easy_opens_two_rungs_and_still_counts_as_no_help_without_the_answer():
    fresh("easy")
    hint = call(action="hint")["hint"]
    assert hint["rung"] == 2 and hint["nudge"] and hint["hint"]
    lid = G.game.lid
    call(action="run", code=levels.BY_ID[lid]["fix"])
    assert lid in G.game.state["fixed"] and lid in G.game.state["unaided"]


def test_hard_has_no_answer_step_and_hides_one_opened_earlier():
    fresh("hard")
    assert rungs(2) == [1, 2]
    assert not call(action="hint")["ok"] and not call(action="apply")["ok"]
    fresh("normal")
    rungs(3)
    view = call(action="difficulty", level="hard")
    assert view["hint"]["answer"] == [] and not view["hint"]["can_apply"] and not call(action="apply")["ok"]


def test_the_choice_is_never_saved_and_a_bad_level_is_refused():
    fresh("easy")
    assert "difficulty" not in json.dumps(G.get_state())
    assert not call(action="difficulty", level="extreme")["ok"] and G.difficulty == "easy"
