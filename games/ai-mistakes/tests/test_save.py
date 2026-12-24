"""The save widget's contract: get_state round-trips through JSON, and a bad or old save never blocks play."""

import json

import cases
import game
from play import do, fresh, solve


def roundtrip():
    data = json.loads(json.dumps(game.get_state()))
    fresh()
    game.load_state(data)
    return data


def test_a_fresh_game_saves_almost_nothing():
    fresh()
    assert game.get_state() == {"schema": 1}


def test_progress_survives_a_save_and_load():
    fresh()
    for cid in cases.ORDER[:4]:
        solve(cid)
    do("pick", case=cases.ORDER[4])
    do("hint", rung="nudge")
    do("change", op="remove", id=cases.BY_ID[cases.ORDER[4]]["train"][0]["id"])
    before = game.get_state()
    totals = do("open")["totals"]
    assert roundtrip() == before
    assert game.get_state() == before
    view = do("open")
    assert view["totals"] == totals and view["case"]["id"] == cases.ORDER[4]


def test_bad_fields_fall_back_on_their_own():
    fresh()
    game.load_state({"schema": 1, "cur": 7, "best": {cases.ORDER[0]: 3, cases.ORDER[1]: 9, "nope": 3, cases.ORDER[2]: True},
                     "sharp": "abc", "reason": [cases.ORDER[0], 4, "nope"], "rungs": [1], "tally": {"fixes": -4, "hints": 2}})
    p = game.game.p
    assert p.best == {cases.ORDER[0]: 3} and p.sharp == set() and p.reason == {cases.ORDER[0]} and p.rungs == {}
    assert p.tally == {"fixes": 0, "hints": 2, "verdicts": 0} and p.current == cases.ORDER[0]


def test_junk_and_unknown_layouts_are_never_half_read():
    for junk in (None, 5, "x", [], {"schema": 99, "best": {cases.ORDER[0]: 3}}, {"schema": "1", "best": {cases.ORDER[0]: 3}}):
        fresh()
        game.load_state(junk)
        assert game.game.p.best == {} and do("open")["case"]["id"] == cases.ORDER[0]
