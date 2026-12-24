"""Milestone 2: the engine's requests, ticking, the calculator and the save contract."""

import json

import calc
import catalog
import game
import rocket


def call(request):
    return json.loads(game.handle(json.dumps(request)))


def fresh():
    return call({"action": "reset"})


def right_answer(sheet):
    if sheet["kind"] == "pick":
        return {"action": "answer", "option": catalog.winner(sheet)}
    return {"action": "answer", "text": sheet["answer"]}


def test_a_fresh_game_saves_as_empty_and_opens_the_first_sheet():
    view = fresh()
    assert game.get_state() == {} and view["sheet"]["id"] == "p1" and view["totals"]["ticked"] == 0
    assert "method" in view["sheet"] and view["sheet"]["method"] == [] and view["sheet"]["answer_text"] == ""


def test_wrong_is_never_penalised_and_offers_the_first_line():
    fresh()
    view = call({"action": "answer", "text": "1"})
    assert view["sheet"]["tries"] == 1 and not view["sheet"]["ticked"] and view["sheet"]["first_line"] == ""
    view = call({"action": "peek"})
    assert view["sheet"]["first_line"] == catalog.BY_ID["p1"]["method"][0]
    view = call({"action": "answer", "text": "nonsense"})
    assert view["sheet"]["tries"] == 1 and not view["ok"]


def test_every_sheet_ticks_with_its_answer_and_lights_the_rocket():
    fresh()
    for sheet in catalog.ALL:
        call({"action": "sheet", "id": sheet["id"]})
        view = call(right_answer(sheet))
        assert view["ok"] and view["sheet"]["ticked"] and view["sheet"]["answer_text"], sheet["id"]
        assert len(view["sheet"]["method"]) >= 3
    assert view["totals"]["ticked"] == catalog.TOTAL and view["totals"]["percent"] == 100
    assert view["pad"].count('class="seg lit"') == catalog.TOTAL
    assert not call({"action": "next"})["ok"]


def test_next_wraps_to_the_first_unticked_sheet():
    fresh()
    call({"action": "sheet", "id": "p2"})
    call(right_answer(catalog.BY_ID["p2"]))
    call({"action": "sheet", "id": catalog.ALL[-1]["id"]})
    assert call({"action": "next"})["sheet"]["id"] == "p1"
    assert call({"action": "next"})["sheet"]["id"] == "p3"


def test_bad_requests_are_answered_not_crashed():
    fresh()
    for request in ({"action": "sheet", "id": "zz"}, {"action": "answer"}, {"action": "answer", "option": True}, {"action": "sheet", "id": 3},
                    {"action": "calc", "text": "__import__"}, {"action": "nope"}):
        reply = call(request)
        assert "error" in reply or reply["ok"] is False or reply["calc"], request
    assert json.loads(game.handle("not json"))["error"] and json.loads(game.handle("[]"))["error"]
    call({"action": "sheet", "id": "p5"})
    assert not call({"action": "answer", "option": 7})["ok"]
    assert not call({"action": "answer", "text": "2"})["ok"]


def test_the_calculator_is_exact_and_safe():
    assert calc.calculate("30 / 2 x 3") == ("45", "")
    assert calc.calculate("0.1+0.2")[0] == "0.3"
    assert calc.calculate("1\u00f73") == ("0.333333", "Shown to 6 decimal places.")
    assert calc.calculate("007*2")[0] == "14" and calc.calculate("2*0.05")[0] == "0.1"
    for bad in ("", "1/0", "2**9", "a+1", "1+", "9" * 80, "(" * 30 + "1", None, "99999999*99999999*9"):
        assert calc.calculate(bad)[0] == "", bad


def test_save_and_load_round_trip_and_ignore_rubbish():
    fresh()
    call({"action": "answer", "text": "1"})
    call({"action": "peek"})
    call({"action": "sheet", "id": "p3"})
    call(right_answer(catalog.BY_ID["p3"]))
    saved = json.loads(json.dumps(game.get_state()))
    assert saved["ticked"] == ["p3"] and saved["tries"] == {"p1": 1} and saved["first"] == ["p3"]
    fresh()
    game.load_state(saved)
    assert game.get_state() == saved
    for rubbish in (None, [], "x", {"ticked": "p1"}, {"ticked": ["p1", "p1", "zz", 4], "first": ["p2"], "tries": {"p1": -1, "p2": True}, "current": 9}):
        game.load_state(rubbish)
        state = game.get_state()
        assert state.get("ticked", []) in ([], ["p1"]) and "tries" not in state and "first" not in state
    fresh()


def test_the_pad_view_says_its_counts_in_words_and_marks_lit_panels():
    svg = rocket.pad_svg([3, 0, 0, 0, 0])
    assert svg.count('class="seg lit"') == 3 and svg.count('class="seg-mark"') == 3 and "Pad: 3 of 8 lit" in svg
    assert 'class="om-flame"' in rocket.pad_svg([8] * 5, launched=True) and "om-flame" not in svg
