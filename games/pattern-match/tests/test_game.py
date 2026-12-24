"""The engine through `handle`: playing, clearing, hints, practice and the save contract."""

import json

import game
import gen
import tapes
from helpers import clear, clear_all, fresh, h


def test_a_fresh_game_saves_as_nothing():
    view = fresh()
    assert game.get_state() == {}
    assert view["totals"]["cleared"] == 0 and view["tape"]["id"] == "c1t1" and view["tape"]["par"] > 0


def test_typing_marks_the_lines_and_clearing_fills_the_log():
    fresh()
    part = h("type", pattern="ERN")
    assert not part["tape"]["cleared_now"] and "static still caught" in part["message"] and part["log"] == []
    done = h("type", pattern="TERN")
    assert done["tape"]["cleared_now"] and done["totals"]["cleared"] == 1 and done["log"][0]["id"] == "c1t1"
    assert "Signal Log" in done["message"] and "Plain characters" in done["message"]
    assert [t["id"] for t in done["toolbox"] if t["known"]] == ["literal"]
    assert h("type", pattern="TER")["totals"]["cleared"] == 1       # a cleared tape stays cleared


def test_errors_are_sentences_and_nothing_breaks():
    fresh()
    for pattern in ("(", "[", "*", "a" * 500, "é", "((a{99}){99}){99}"):
        reply = h("type", pattern=pattern)
        assert reply["ok"] is False and reply["message"] and reply["tape"]["status"] in ("error", "tangled")
    for request in ({"action": "type", "pattern": 5}, {"action": "tape", "id": "zz"}, {"action": "tape", "id": 3}, {"action": "step", "by": 9},
                    {"action": "code", "code": "no"}, {"action": "use"}):
        assert h(**request)["ok"] is False
    assert json.loads(game.handle("nonsense"))["error"] and h("fly")["error"]


def test_the_shortest_pattern_is_kept_and_earns_par():
    fresh()
    long = clear("c3t1", "<hm{1,}>")
    assert long["tape"]["best"] == "<hm{1,}>" and not long["tape"]["par_mark"]
    short = h("type", pattern=tapes.short_of(tapes.BY_ID["c3t1"]))
    assert short["tape"]["par_mark"] and short["totals"]["pars"] == 1 and "Par mark" in short["message"]
    again = h("type", pattern="<hm{1,}>")
    assert again["tape"]["par_mark"] and again["tape"]["best"] == tapes.short_of(tapes.BY_ID["c3t1"])


def test_the_hint_ladder_and_using_the_answer():
    fresh()
    for rung in (1, 2, 3):
        view = h("hint")
        hint = view["tape"]["hint"]
        assert hint["rung"] == rung and bool(hint["nudge"]) and bool(hint["hint"]) == (rung > 1) and bool(hint["answer"]) == (rung > 2)
    assert not h("hint")["ok"]
    used = h("use")
    assert used["tape"]["cleared_now"] and used["tape"]["pattern"] == tapes.BY_ID["c1t1"]["ref"]
    assert "c1t1" not in game.game.unaided
    again = h("again")
    assert again["tape"]["hint"]["rung"] == 0 and again["tape"]["pattern"] == "" and again["tape"]["cleared"]
    h("type", pattern="TERN")
    assert "c1t1" in game.game.unaided


def test_moving_between_tapes():
    fresh()
    assert h("step", by=-1)["tape"]["id"] == "c6t6"
    assert h("step", by=1)["tape"]["id"] == "c1t1"
    clear("c1t2")
    assert h("tape", id="c1t1") and h("next")["tape"]["id"] == "c1t3"
    assert h("tape", id="c6t3")["tape"]["labels"] == ["who"]


def test_practice_tapes_clear_and_count():
    fresh()
    view = h("practice")
    assert view["tape"]["practice"] and view["tape"]["par"] is None
    code = view["tape"]["code"]
    done = h("type", pattern=gen.make(code)["ref"])
    assert done["tape"]["cleared_now"] and done["totals"]["practice"] == 1 and done["totals"]["cleared"] == 0
    other = h("practice")
    assert other["tape"]["code"] != code
    typed = h("code", code=code.split("-")[1].lower())
    assert typed["tape"]["code"] == code and typed["tape"]["cleared"]
    assert h("next")["tape"]["id"] == "c1t1"


def test_everything_can_be_cleared_and_the_save_round_trips():
    fresh()
    out = clear_all()
    assert out["totals"]["cleared"] == 36 and out["totals"]["percent"] == 100 and out["totals"]["pars"] == 36
    assert out["sky"].count("pm-star lit") == 36 and len(out["log"]) == 36
    h("tape", id="c2t2")
    h("hint")
    state = json.loads(json.dumps(game.get_state()))
    fresh()
    game.load_state(state)
    assert json.loads(json.dumps(game.get_state())) == state
    assert h("open")["totals"]["cleared"] == 36


def test_a_saved_pattern_that_does_not_clear_is_dropped_not_trusted():
    fresh()
    game.load_state({"best": {"c1t1": "nothing", "c1t2": "ZX", "zz": "a", "c1t3": 5, "c6t6": "((a{99}){99}){99}"},
                     "log": ["c1t2", "c1t2", 7], "tools": {"literal": ["c1t2", "ZX"], "star": ["c1t2", "ZX"], "dot": ["nope", "."], "bogus": ["c1t2", "ZX"]},
                     "practice": {"bad": "x", gen.code_number(1): "zzzz"}, "unaided": ["c1t1", "c1t2", 4], "rungs": {"c1t1": 9, "c1t2": 2},
                     "asked": [1], "next_code": "7", "current": "zz", "drafts": {"c1t1": ["x"], "c1t3": "7"}})
    assert game.get_state() == {"drafts": {"c1t3": "7"}, "best": {"c1t2": "ZX"}, "log": ["c1t2"], "tools": {"literal": ["c1t2", "ZX"]},
                                "unaided": ["c1t2"], "rungs": {"c1t2": 2}, "asked": {"c1t2": 2}, "achievements_earned": ["first_catch"], "schema": 1}
    for junk in (None, [], 3, {"best": []}, {"practice": {"x" * 99: "a"}}):
        game.load_state(junk)
        assert game.get_state() == {}


def test_no_clock_no_randomness_and_no_network_in_the_engine():
    import re
    from pathlib import Path
    for path in Path(game.__file__).parent.glob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(?:import|from)\s+(random|time|datetime|urllib|socket|requests)\b", source, flags=re.M), path.name
