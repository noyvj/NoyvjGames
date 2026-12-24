"""Milestone 4: stage 5, the seeded Practice Pad (proved exact for 2,000 seeds) and the launch."""

import json
from fractions import Fraction

import pytest

import catalog
import check
import game
import gen
import units


def call(request):
    return json.loads(game.handle(json.dumps(request)))


@pytest.fixture(autouse=True)
def _fresh():
    call({"action": "reset"})


def right_answer(sheet):
    if sheet["kind"] == "pick":
        return {"action": "answer", "option": catalog.winner(sheet)}
    return {"action": "answer", "text": sheet["answer"]}


def test_there_are_forty_checklist_items_in_five_stages():
    assert catalog.TOTAL == 40 and len(catalog.STAGES) == 5 and all(len(catalog.in_stage(i)) == 8 for i in range(5))


@pytest.mark.parametrize("stage", range(5))
def test_practice_is_exact_and_unambiguous_for_two_thousand_seeds(stage):
    for i in range(2000):
        text = "ORBITMATHS-%05d" % i
        number = 1 + i % 9
        s = gen.sheet(text, stage, number)
        exact = check.solve_expr(s["expr"], s["givens"], s["unit"])
        assert check.terminates(exact, s["places"]), (text, s["title"])
        assert check.text_of(exact, s["places"]) == s["answer"], (text, s["title"], s["givens"])
        assert s["answer"] in s["method"][-1], (text, s["method"][-1], s["answer"])
        assert check.names(s["expr"]) == {g[0] for g in s["givens"]}
        assert exact > 0 and all(Fraction(g[2]) > 0 for g in s["givens"])
        assert all(g[3] in units.UNITS for g in s["givens"]) and s["ask"].endswith("?")


def test_practice_units_are_explained_when_mixed():
    for stage in range(5):
        for number in range(1, 10):
            s = gen.sheet(gen.DEFAULT_SEED, stage, number)
            codes = [g[3] for g in s["givens"]] + [s["unit"]]
            text = " ".join(s["reminders"]).lower()
            for base in ("mass", "length", "time"):
                seen = {units.parts(c)[base] for c in codes if base in units.parts(c)}
                if len(seen) > 1:
                    assert all(units.UNITS[c][0] in text or units.UNITS[c][1] in text for c in seen), (stage, number, s["title"])


def test_the_same_seed_and_number_give_the_same_sheet():
    a = gen.sheet("ORBITMATHS-ABCDE", 2, 4)
    assert a == gen.sheet("ORBITMATHS-ABCDE", 2, 4) and a != gen.sheet("ORBITMATHS-ABCDF", 2, 4)


def test_practice_counts_and_moves_on_without_touching_the_checklist():
    view = call({"action": "practice", "stage": 1})
    assert view["sheet"]["practice"] and view["sheet"]["id"] == "x:0:1"
    sheet = game.game.sheet()
    view = call(right_answer(sheet))
    assert view["sheet"]["ticked"] and view["practice"]["solved"] == 1 and view["totals"]["ticked"] == 0
    assert not call(right_answer(sheet))["ok"], "a solved practice sheet cannot be counted twice"
    view = call({"action": "practice_next", "stage": 1})
    assert view["sheet"]["id"] == "x:0:2" and not view["sheet"]["ticked"]
    call({"action": "answer", "text": "1"})
    view = call({"action": "practice_next", "stage": 1})
    assert game.get_state().get("tries") is None, "marks of a skipped practice sheet are put away"
    assert not call({"action": "practice", "stage": 9})["ok"]


def test_a_typed_seed_restarts_the_numbering_and_a_bad_one_is_refused():
    call({"action": "practice", "stage": 2})
    view = call({"action": "practice_seed", "text": "k7f2q"})
    assert view["practice"]["seed"] == "ORBITMATHS-K7F2Q" and view["sheet"]["id"] == "x:1:1"
    assert not call({"action": "practice_seed", "text": "nope!"})["ok"]
    assert call({"action": "practice_new"})["practice"]["seed"] != "ORBITMATHS-K7F2Q"


def test_launch_needs_every_stage_then_can_be_watched_again():
    assert not call({"action": "launch"})["ok"]
    for sheet in catalog.ALL:
        call({"action": "sheet", "id": sheet["id"]})
        view = call(right_answer(sheet))
    assert view["launch"] == {"available": True, "launched": False} and "om-flame" not in view["pad"]
    view = call({"action": "launch"})
    assert view["launch"]["launched"] and "om-flame" in view["pad"] and view["totals"]["stages_lit"] == 5
    assert call({"action": "launch"})["ok"]


def test_practice_and_launch_save_round_trip():
    call({"action": "practice", "stage": 3})
    call(right_answer(game.game.sheet()))
    call({"action": "practice_next", "stage": 3})
    call({"action": "answer", "text": "1"})
    saved = json.loads(json.dumps(game.get_state()))
    assert saved["practice"]["solved"] == 1 and saved["current"] == "x:2:2" and saved["tries"] == {"x:2:2": 1}
    call({"action": "reset"})
    game.load_state(saved)
    assert game.get_state() == saved
    game.load_state({"current": "x:9:1", "practice": {"seed": 5, "number": "no", "solved": -1}, "launched": True, "practice_first": True})
    assert game.get_state() == {}
