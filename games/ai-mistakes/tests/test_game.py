"""The rules of a check through the same requests the page sends: verdict, kind, marks, the Fix step, suggestions and what the view hides."""

import json

import pytest

import cases
import game
import kinds
from casekit import UNSURE
from play import do, fresh, solve, stored_change

FINE = cases.FINE[0]
BAD = cases.MISTAKES[0]


def test_right_first_time_is_clean_and_counts():
    fresh()
    view = solve(BAD["id"])
    assert view["case"]["result"]["mark"] == 3 and view["case"]["result"]["kind"] == BAD["kind"]
    assert view["totals"]["checked"] == 1 and view["totals"]["spotted"] == 1 and view["totals"]["kinds"] == 1
    assert BAD["id"] in game.game.p.sharp and BAD["id"] in game.game.p.reason


def test_a_wrong_kind_is_only_steady_and_nothing_is_lost():
    fresh()
    do("pick", case=BAD["id"])
    view = do("verdict", mistake=True)
    assert view["case"]["verdict_ok"] and len(view["case"]["choices"]) == 4
    wrong = next(k for k in BAD["choices"] if k != BAD["kind"])
    view = do("kind", kind=wrong)
    assert not view["case"]["solved"] and "Not that one" in view["message"]
    assert do("kind", kind=wrong)["ok"] is False                         # already tried
    view = do("kind", kind=BAD["kind"])
    assert view["case"]["result"]["mark"] == 2 and BAD["id"] not in game.game.p.reason


def test_a_wrong_verdict_is_rough_and_a_replay_can_raise_it_but_never_lower_it():
    fresh()
    do("pick", case=BAD["id"])
    view = do("verdict", mistake=False)
    assert not view["case"]["solved"] and "Look again" in view["message"]
    do("verdict", mistake=True)
    assert do("kind", kind=BAD["kind"])["case"]["result"]["mark"] == 1
    assert solve(BAD["id"])["case"]["best"] == 3
    do("retry")
    do("verdict", mistake=False)
    do("verdict", mistake=True)
    assert do("kind", kind=BAD["kind"])["case"]["best"] == 3


def test_a_fine_case_is_solved_by_saying_fine():
    fresh()
    do("pick", case=FINE["id"])
    assert do("verdict", mistake=True)["case"]["solved"] is False
    view = do("verdict", mistake=False)
    assert view["case"]["result"]["fine"] and view["case"]["result"]["mark"] == 1
    assert view["totals"]["spotted"] == 0


def test_the_view_says_nothing_about_truth_or_kind_before_it_is_solved():
    fresh()
    for c in cases.ALL:
        view = do("pick", case=c["id"])["case"]
        assert view["result"] is None and view["choices"] == []
        shown = dict(view)
        shown.pop("hints")                                            # the suggestion texts are only shown when asked
        text = json.dumps(shown)
        assert '"truth"' not in text and '"kind"' not in text and c["why"] not in text


@pytest.mark.parametrize("cid", [c["id"] for c in cases.ALL if c["kind"]])
def test_the_stored_change_can_be_made_in_the_game(cid):
    fresh()
    c = cases.BY_ID[cid]
    do("pick", case=cid)
    before = do("open")["case"]["answer"]
    change = stored_change(c)
    if change["op"] == "relabel":
        view = do("change", op="relabel", id=change["id"])
    else:
        view = do("change", **change)
    after = view["case"]["after"]
    assert after is not None
    if c["truth"] != UNSURE and c["kind"] != "right_wrong":
        assert after["label"] == c["truth"] and cid in game.game.p.fixed
    else:
        assert after["label"] != before["label"] or after["conf"] <= before["conf"] - 20
        assert cid not in game.game.p.fixed


def test_one_change_at_a_time_and_it_can_be_undone():
    fresh()
    c = cases.ALL[0]
    do("pick", case=c["id"])
    first, second = c["train"][0]["id"], c["train"][1]["id"]
    view = do("change", op="remove", id=first)
    assert [t["removed"] for t in view["case"]["train"]][:2] == [True, False]
    view = do("change", op="remove", id=second)
    assert [t["removed"] for t in view["case"]["train"]][:2] == [False, True]
    assert do("change", op="remove", id=second)["case"]["after"] is None          # pressing again puts it back
    view = do("change", op="relabel", id=first)
    assert view["case"]["train"][0]["was"]
    assert do("change", op="relabel", id=first)["case"]["after"] is None          # two answers: back round to the start
    do("change", op="remove", id=first)
    assert do("change", op="reset", id=None)["case"]["after"] is None
    assert do("change", op="remove", id="nope")["ok"] is False
    assert do("change", op="explode", id=first)["ok"] is False


def test_suggestions_open_one_rung_at_a_time():
    fresh()
    do("pick", case=BAD["id"])
    assert do("hint", rung="answer")["ok"] is False
    assert do("show_me")["ok"] is False
    do("hint", rung="nudge")
    view = do("hint", rung="hint")
    assert any(t["hinted"] for t in view["case"]["train"])
    view = do("hint", rung="answer")
    assert view["case"]["can_show"] and kinds.NAME[BAD["kind"]] in view["case"]["hints"]["answer"]
    assert do("show_me")["case"]["after"] is not None
    assert do("verdict", mistake=True)["case"]["verdict_ok"]
    assert do("kind", kind=BAD["kind"])["case"]["result"]["mark"] == 2            # the answer rung caps the mark
    assert game.game.p.rungs[BAD["id"]] == 3 and game.game.p.tally["hints"] == 3


def test_every_chapter_is_open_and_next_finds_unchecked_cases():
    fresh()
    assert do("pick", case=cases.ORDER[-1])["case"]["position"] == cases.TOTAL
    assert do("next")["case"]["id"] == cases.ORDER[0]
    solve(cases.ORDER[1])
    do("pick", case=cases.ORDER[0])
    assert do("next")["case"]["id"] == cases.ORDER[2]
    assert do("prev")["case"]["id"] == cases.ORDER[1]


def test_every_case_can_be_checked_clean():
    fresh()
    for cid in cases.ORDER:
        assert solve(cid)["case"]["result"]["mark"] == 3, cid
    totals = do("open")["totals"]
    assert totals["checked"] == cases.TOTAL == totals["clean"] and totals["percent"] == 100


def test_bad_requests_are_answered():
    fresh()
    assert json.loads(game.handle("not json"))["error"]
    assert json.loads(game.handle("[1]"))["error"]
    assert json.loads(game.handle('{"action": "zzz"}'))["error"]
    for request in ({"action": "pick", "case": 5}, {"action": "verdict"}, {"action": "kind", "kind": "few"}):
        assert json.loads(game.handle(json.dumps(request)))["ok"] is False
