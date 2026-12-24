"""Milestone 3: the hint ladder, difficulty, the three-goals strip and the Notebook."""

import json

import pytest

import catalog
import game
import goals
import hints
import notebook


def call(request):
    return json.loads(game.handle(json.dumps(request)))


@pytest.fixture(autouse=True)
def _fresh():
    call({"action": "difficulty", "level": "normal"})
    call({"action": "reset"})
    yield
    call({"action": "difficulty", "level": "normal"})


def test_every_page_is_used_by_at_least_one_sheet_and_every_sheet_has_a_page():
    used = {s["page"] for s in catalog.ALL}
    assert used == set(notebook.PAGE_IDS) and len(notebook.PAGES) == 20
    for _pid, title, lines in notebook.PAGES:
        assert title and 1 <= len(lines) <= 3 and all(len(t) < 160 for t in lines)


def test_the_ladder_has_three_rungs_and_the_last_one_still_lets_the_item_tick():
    view = call({"action": "hint"})
    assert view["hint"]["nudge"] and not view["hint"]["hint"]
    view = call({"action": "hint"})
    assert view["hint"]["hint"] and not view["hint"]["answer"]
    view = call({"action": "hint"})
    assert view["hint"]["fill"] == "45" and view["hint"]["answer"][-1].startswith("Answer:") and not view["hint"]["can_ask"]
    assert not call({"action": "hint"})["ok"]
    view = call({"action": "answer", "text": view["hint"]["fill"]})
    assert view["sheet"]["ticked"] and view["totals"]["ticked"] == 1
    assert "first" not in game.get_state(), "an answer filled in from the last rung is not a first try"


def test_easy_opens_two_rungs_and_hard_has_no_answer_rung():
    call({"action": "difficulty", "level": "easy"})
    view = call({"action": "hint"})
    assert view["hint"]["nudge"] and view["hint"]["hint"] and view["hint"]["rung"] == 2
    call({"action": "reset"})
    call({"action": "difficulty", "level": "hard"})
    call({"action": "hint"})
    view = call({"action": "hint"})
    assert view["hint"]["max"] == 2 and not view["hint"]["can_ask"] and not call({"action": "hint"})["ok"]
    assert not call({"action": "difficulty", "level": "x"})["ok"]


def test_every_sheet_has_an_answer_rung_that_really_answers_it():
    for sheet in catalog.ALL:
        h = hints.view(sheet, False, 3, "normal")
        if sheet["kind"] == "pick":
            assert h["option"] == catalog.winner(sheet)
        else:
            assert h["fill"] == sheet["answer"]


def test_three_goals_show_and_move_on():
    view = call({"action": "open"})
    assert [g["id"] for g in view["goals"]] == ["first", "ten", "stage"]
    view = call({"action": "answer", "text": "45"})
    assert [g["id"] for g in view["goals"]] == ["ten", "stage", "first_tries"] and view["pages"] == 1
    assert goals.next_goals({"ticked": 99, "best_stage": 8, "first": 99, "pages": 99, "stages_lit": 9, "practice": 99, "launched": 1}) == []


def test_notebook_pages_fill_from_ticked_sheets():
    view = call({"action": "answer", "text": "45"})
    page = next(p for p in view["notebook"] if p["id"] == "ratio")
    assert page["filled"] and page["lines"]
    other = next(p for p in view["notebook"] if p["id"] == "orbit")
    assert not other["filled"] and not other["lines"] and other["where"] == "Orbit, Transfer"


def test_hints_are_saved_and_cleaned():
    call({"action": "hint"})
    saved = game.get_state()
    assert saved["rungs"] == {"p1": 1} and saved["hints_used"] == 1
    call({"action": "reset"})
    game.load_state(saved)
    assert game.get_state() == saved
    game.load_state({"rungs": {"p1": 9, "zz": 1, "p2": True}, "hints_used": -4})
    assert game.get_state() == {}
