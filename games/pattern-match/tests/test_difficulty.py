"""AN-17: the difficulty choice only changes the suggestion ladder."""

import json

import game as G
import tapes


def call(**request):
    return json.loads(G.handle(json.dumps(request)))


def fresh(level):
    G.game.__init__()
    return call(action="difficulty", level=level)


def teardown_function():
    fresh("normal")


def rungs(n):
    return [call(action="hint")["tape"]["hint"]["rung"] for _ in range(n)]


def test_normal_is_unchanged():
    view = fresh("normal")
    assert view["difficulty"] == "normal" and view["hint_top"] == 3
    assert rungs(3) == [1, 2, 3]


def test_easy_opens_two_rungs_and_still_counts_as_no_help_without_the_answer():
    fresh("easy")
    assert rungs(1) == [2]
    tape = tapes.BY_ID[G.game.current]
    call(action="type", pattern=tape["ref"])
    assert tape["id"] in G.game.best and tape["id"] in G.game.unaided


def test_hard_has_no_answer_step_and_hides_one_opened_earlier():
    fresh("hard")
    assert rungs(2) == [1, 2]
    assert not call(action="hint")["ok"] and not call(action="use")["ok"]
    fresh("normal")
    rungs(3)
    view = call(action="difficulty", level="hard")
    assert view["tape"]["hint"]["answer"] == "" and not call(action="use")["ok"]


def test_the_choice_is_never_saved_and_a_bad_level_is_refused():
    fresh("easy")
    assert G.get_state() == {}
    assert not call(action="difficulty", level="extreme")["ok"] and G.difficulty == "easy"
