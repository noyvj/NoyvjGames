"""AN-17: the difficulty choice only changes the suggestion ladder."""

import json

import game as G
import jobs


def call(**request):
    return json.loads(G.handle(json.dumps(request)))


def teardown_function():
    call(action="difficulty", level="normal")


def fresh(level):
    call(action="reset")
    call(action="job", id=jobs.SETS[0][2][0]["id"])
    return call(action="difficulty", level=level)


def rungs(n):
    return [call(action="hint")["job"]["hint"]["rung"] for _ in range(n)]


def test_normal_is_unchanged_and_easy_opens_two_rungs():
    fresh("normal")
    assert rungs(3) == [1, 2, 3]
    fresh("easy")
    hint = call(action="hint")["job"]["hint"]
    assert hint["rung"] == 2 and hint["nudge"] and hint["ghost"] and not hint["place"]


def test_hard_has_no_whole_board_and_hides_one_opened_earlier():
    fresh("hard")
    assert rungs(2) == [1, 2]
    assert not call(action="hint")["ok"] and not call(action="place_answer")["ok"]
    fresh("normal")
    rungs(3)
    hint = call(action="difficulty", level="hard")["job"]["hint"]
    assert hint["rung"] == 2 and not hint["place"] and not call(action="place_answer")["ok"]


def test_the_choice_is_never_saved_and_a_bad_level_is_refused():
    fresh("easy")
    assert "difficulty" not in json.dumps(G.get_state())
    assert not call(action="difficulty", level="extreme")["ok"] and G.difficulty == "easy"
