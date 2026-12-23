"""FY-61: the optional harder way, reading a spirit's habits from signs in the rooms instead of hearing the client's account."""

import pytest

import casework as cw
import game
import lexicon as lx
import progress
from helpers import call, solve_with_hints


@pytest.fixture(autouse=True)
def clean():
    game.game.__init__()
    call(action="signs", on=False)
    call(action="difficulty", level="normal")
    yield
    call(action="signs", on=False)
    game.game.__init__()


def _case_with_account():
    return next(cid for cid in progress.ORDER if progress.DATA[cid]["accounts"])


def test_the_client_account_is_still_the_default():
    game.game._enter(_case_with_account())
    v = call(action="open")
    assert v["signs"] is False and v["signs_note"] == ""
    assert v["accounts"][0]["line"] in lx.BH_LINE.values()


def test_every_habit_has_three_signs_of_its_own_that_never_name_it():
    lines = [line for options in lx.SIGNS.values() for line in options]
    assert set(lx.SIGNS) == {b for d in progress.DATA.values() for b, _r in d["accounts"]} | set(lx.BH_KEEPSAKE)
    assert all(len(options) == 3 for options in lx.SIGNS.values()) and len(set(lines)) == len(lines)
    for behaviour, options in lx.SIGNS.items():
        for line in options:
            assert behaviour not in line.lower() and lx.BH_LINE[behaviour] not in line


def test_a_sign_appears_only_once_its_room_is_walked_into():
    cid = _case_with_account()
    game.game._enter(cid)
    case = game.game.case
    v = call(action="signs", on=True)
    assert v["signs"] and v["accounts"] == [] and v["signs_note"]
    room, line = case.signs()[0]
    v = call(action="go", room=room)
    assert line in v["room"]["text"] and line in v["log"][-1]["msg"]
    assert [a["line"] for a in v["accounts"]] == [line]
    assert not any(a["line"] in lx.BH_LINE.values() for a in v["accounts"])


def test_the_could_be_list_leaves_the_habits_to_the_player():
    for cid in progress.ORDER:
        case = game.compiled(cid)
        if not case.accounts:
            continue
        st = case.new_state()
        for r in range(len(case.rooms)):
            st, _ = case.apply(st, ("go", r))
        for s in range(case.n):
            heard, unheard = case.candidates(st, s), case.candidates(st, s, heard=False)
            assert set(heard) <= set(unheard), cid
    assert any(len(game.compiled(c).candidates(game.compiled(c).new_state(), 0, heard=False))
               > len(game.compiled(c).candidates(game.compiled(c).new_state(), 0)) for c in progress.ORDER)


def test_the_keepsake_line_shows_the_sign_and_not_its_meaning():
    cid = next(c for c in progress.ORDER if progress.DATA[c]["keepsake"])
    game.game._enter(cid)
    case = game.game.case
    call(action="signs", on=True)
    call(action="go", room=case.keep_room)
    v = call(action="look")
    assert lx.BH_KEEPSAKE[case.keep_bh] in v["notebook"]["keepsake_line"]
    assert lx.BH_LINE[case.keep_bh] not in v["notebook"]["keepsake_line"]


def test_it_is_never_saved_and_changes_no_cost_or_seal():
    cid = _case_with_account()
    game.game._enter(cid)
    call(action="go", room=0)
    plain = game.get_state()
    call(action="signs", on=True)
    assert game.get_state() == plain
    assert call(action="reset")["signs"] is True
    assert not call(action="signs", on="yes")["ok"]


def test_the_careful_plan_still_finishes_every_case_clean():
    call(action="signs", on=True)
    for cid in progress.ORDER:
        game.game.best = {c: 3 for c in progress.ORDER if c != cid}
        game.game.runs = {}
        game.game._enter(cid)
        v = solve_with_hints()
        assert v["result"]["grade"] == 3, cid
