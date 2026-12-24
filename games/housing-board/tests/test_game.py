"""The engine through its one door: placing, taking out, undo, hearing the board, suggestions, moving, the save and a bad save."""

import json

import game
import rounds
import rules
from helpers import apply, call, fresh, play
from voices import VOICE_IDS


def first():
    return rounds.BY_ID["r01"]


def test_a_fresh_game_saves_as_nothing():
    view = fresh()
    assert game.get_state() == {}
    assert view["round"]["id"] == "r01" and view["round"]["stamp"] == 0
    assert view["totals"]["total"] == 30 and view["totals"]["people"] == 24


def test_place_move_remove_undo_and_restart():
    fresh()
    homes_ = [h["id"] for h in first()["homes"]]
    a, b = [h["id"] for h in first()["households"]][:2]
    view = call(action="place", household=a, home=homes_[0])
    assert view["round"]["homes"][0]["who"] == a and view["totals"]["tally"] == 1
    view = call(action="place", household=a, home=homes_[1])            # moving leaves the first home
    assert [h["who"] for h in view["round"]["homes"]][:2] == ["", a]
    view = call(action="place", household=b, home=homes_[1])            # someone else takes it; a goes back to the list
    assert view["round"]["homes"][1]["who"] == b
    assert not call(action="place", household=b, home=homes_[1])["ok"]
    view = call(action="undo")
    assert view["round"]["homes"][1]["who"] == a
    view = call(action="remove", home=homes_[1])
    assert view["round"]["placed"] == 0 and not call(action="remove", home=homes_[1])["ok"]
    call(action="place", household=a, home=homes_[0])
    view = call(action="restart")
    assert view["round"]["placed"] == 0 and view["totals"]["resets"] == 1 and not call(action="restart")["ok"]


def test_a_settled_round_is_stamped_kept_and_never_lowered():
    fresh()
    view = play("r01")
    assert view["round"]["stamp"] >= rules.GOOD_FIT and view["round"]["best"] == view["round"]["stamp"]
    assert view["totals"]["settled"] == 1 and view["totals"]["met"] == len(first()["best"])
    view = apply({})
    assert view["round"]["stamp"] == 0 and view["round"]["best"] >= rules.GOOD_FIT, "stamps only go up"
    assert view["casebook"]["households"] and view["casebook"]["town"].startswith("<svg")


def test_a_later_chapter_is_locked_until_four_are_settled():
    fresh()
    assert not call(action="round", id="r07")["ok"]
    for rid in ("r01", "r02", "r03"):
        play(rid)
    assert not call(action="round", id="r07")["ok"]
    view = play("r04")
    assert view["chapters"][1]["open"] and "Waiting Lists is now open" in view["message"]
    assert call(action="round", id="r07")["ok"]
    assert call(action="next")["ok"]


def test_step_wraps_among_open_rounds_and_bad_requests_are_refused():
    fresh()
    assert call(action="step", by=-1)["round"]["id"] == "r06"
    assert call(action="step", by=1)["round"]["id"] == "r01"
    for request in ({"action": "step", "by": 2}, {"action": "step", "by": True}, {"action": "round", "id": "r99"}, {"action": "round", "id": 4},
                    {"action": "place", "household": "nobody", "home": "nowhere"}, {"action": "remove", "home": 3}, {"action": "undo"},
                    {"action": "hear", "voice": "mayor"}, {"action": "difficulty", "level": "nightmare"}):
        assert call(**request)["ok"] is False, request
    assert "error" in call(action="dance")
    assert json.loads(game.handle("not json"))["error"]


def test_suggestions_open_one_step_at_a_time():
    fresh()
    view = call(action="open")
    assert view["hint"]["rung"] == 0 and not view["hint"]["nudge"]
    assert not call(action="use")["ok"]
    view = call(action="hint")
    assert view["hint"]["nudge"] and not view["hint"]["hint"]
    view = call(action="hint")
    assert view["hint"]["hint"] and sum(1 for h in view["round"]["homes"] if h["ghost"]) == 1
    view = call(action="hint")
    assert len(view["hint"]["answer"]) == 3
    view = call(action="use")
    assert view["round"]["stamp"] >= rules.GOOD_FIT
    assert call(action="again")["hint"]["rung"] == 0


def test_easy_opens_two_steps_and_hard_has_no_answer():
    fresh()
    call(action="difficulty", level="easy")
    assert call(action="hint")["hint"]["rung"] == 2
    call(action="reset")
    call(action="difficulty", level="hard")
    call(action="hint")
    view = call(action="hint")
    assert view["hint"]["rung"] == 2 and not call(action="hint")["ok"] and not call(action="use")["ok"]
    call(action="difficulty", level="normal")


def test_the_same_round_is_judged_the_same_on_every_difficulty():
    seen = set()
    for level in ("easy", "normal", "hard"):
        fresh()
        call(action="difficulty", level=level)
        seen.add(json.dumps(play("r02")["round"]["voices"]))
    call(action="difficulty", level="normal")
    assert len(seen) == 1


def test_hearing_all_five_before_placing_is_a_fair_hearing_once():
    fresh()
    for v in VOICE_IDS:
        view = call(action="hear", voice=v)
    assert "fair hearing" in view["message"] and game.game.s.fair
    fresh()
    a = first()["households"][0]["id"]
    call(action="place", household=a, home=first()["homes"][0]["id"])
    for v in VOICE_IDS:
        call(action="hear", voice=v)
    assert not game.game.s.fair, "only before anyone is placed"
