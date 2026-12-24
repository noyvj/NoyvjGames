"""The engine as the page drives it, through `handle`, and the save contract."""

import json
import random

import pytest

import achievements
import game
import levels


def h(action, **extra):
    return json.loads(game.handle(json.dumps(dict(extra, action=action))))


@pytest.fixture(autouse=True)
def fresh():
    h("restart")


def fix(lid):
    h("level", id=lid)
    return h("run", code=levels.BY_ID[lid]["fix"])


def test_a_fresh_game_saves_nothing_and_shows_the_first_system():
    v = h("open")
    assert game.get_state() == {} and v["level"]["id"] == "n1" and v["stats"]["fixed"] == 0
    assert [t["status"] for t in v["level"]["tests"]] == ["none"] * 5 and len(v["goals"]) == 3


def test_run_turns_tests_green_and_brings_the_system_online():
    v = h("run")
    assert [t["status"] for t in v["level"]["tests"]].count("fail") >= 1 and v["level"]["tests"][0]["got"] == "125"
    assert not v["level"]["fixed"] and v["level"]["note"] == ""
    v = fix("n1")
    assert v["level"]["fixed"] and "online" in v["message"] and v["level"]["note"] and v["level"]["bug"] == "Wrong operator"
    assert v["ship"][0]["modules"][0]["fixed"] and v["stats"]["green"] == len(levels.BY_ID["n1"]["tests"])
    assert game.get_state()["achievements_earned"] == ["first_green", "tidy_fix"]


def test_a_failing_hidden_case_is_shown_only_when_the_shown_ones_pass():
    lv = levels.BY_ID["n1"]
    lines = ["def fuel_left(full, used):"]
    for args, expected in lv["tests"][:5]:
        lines.append("    if full == %d and used == %d:\n        return %d" % (args[0], args[1], expected))
    v = h("run", code="\n".join(lines))
    assert all(t["status"] == "pass" for t in v["level"]["tests"]) and v["level"]["hidden"]["first"]["status"] == "fail"
    assert not v["level"]["fixed"]


def test_a_syntax_error_says_the_line():
    v = h("run", code="def fuel_left(full, used)\n    return 1")
    assert v["level"]["syntax"]["line"] == 1 and v["message"].startswith("Line 1:")


def test_editing_marks_the_results_old_and_reset_restores():
    h("run")
    v = h("edit", code="def fuel_left(full, used):\n\treturn full - used")
    assert v["level"]["stale"] and v["level"]["code"].endswith("    return full - used")
    v = h("reset")
    assert not v["level"]["changed"] and not v["level"]["stale"] and game.get_state().get("code") is None


def test_the_hint_ladder_opens_one_rung_at_a_time_and_apply_needs_the_answer():
    assert not h("apply")["ok"]
    v = h("hint")
    assert v["hint"]["nudge"].startswith("Look at line 2") and not v["hint"]["hint"]
    h("hint")
    v = h("hint")
    assert v["hint"]["answer"] == [{"line": 2, "old": "    return full + used", "new": "    return full - used"}]
    assert v["hint"]["can_apply"] and not h("hint")["ok"]
    v = h("apply")
    assert v["level"]["code"] == levels.BY_ID["n1"]["fix"] and not v["level"]["fixed"]
    assert h("run")["level"]["fixed"]
    assert game.game.state["unaided"] == [] and "second_opinion" in game.get_state()["achievements_earned"]
    h("reset")
    h("run", code=levels.BY_ID["n1"]["fix"])
    assert game.game.state["unaided"] == ["n1"] and game.game.state["clean"] == ["n1"]      # Reset gives a fresh try


def test_reading_a_failing_test_before_run_counts_once():
    h("run")
    h("read", test=0)
    h("read", test=1)
    h("run")
    h("run")
    assert game.game.state["careful"] == 1
    assert not h("read", test=99)["ok"]


def test_tidy_means_only_the_buggy_lines_changed():
    h("run", code="def fuel_left(full, used):\n    spare = full - used\n    return spare")
    assert game.game.state["fixed"] == ["n1"] and game.game.state["tidy"] == []
    h("run", code=levels.BY_ID["n1"]["fix"] + "\n\n")
    assert game.game.state["tidy"] == ["n1"]


def test_next_walks_to_the_next_unfixed_system():
    fix("n2")
    h("level", id="n1")
    assert h("next")["level"]["id"] == "n3"


def test_every_system_can_be_fixed_in_any_order_and_all_fourteen_are_earned():
    for i in range(10):
        h("level", id="c1")
        h("read", test=0)
        h("run")
        h("reset")
    for _ in range(3):
        h("hint")
    h("reset")
    for lid in reversed(levels.ORDER):
        fix(lid)
    v = h("open")
    assert v["achievements_summary"]["earned"] == 14, [a["id"] for a in v["achievements"] if not a["earned"]]
    assert v["stats"]["percent"] == 100 and v["stats"]["kinds"] == 12 and v["goals"] == []
    assert not h("next")["ok"]
    assert game.get_state()["achievements_earned"] == list(achievements.IDS)


def test_a_save_round_trips_and_loading_runs_nothing():
    fix("n1")
    h("level", id="c2")
    h("edit", code="def can_dock(speed, aligned):\n    while True:\n        pass")
    h("hint")
    saved = json.loads(json.dumps(game.get_state()))
    game.game.__init__()
    game.load_state(saved)
    assert game.get_state() == saved and game.game.results == {}
    v = h("open")
    assert v["level"]["id"] == "c2" and v["hint"]["rung"] == 1 and all(t["status"] == "none" for t in v["level"]["tests"])


def test_junk_saves_fall_back_field_by_field():
    for junk in (None, [], "x", {"current": "zz", "fixed": "n1"}, {"code": {"n1": 5, "zz": "a"}, "rungs": {"n1": 9}}, {"tally": {"runs": True}},
                 {"clean": ["n1"], "attempt": {"n1": 3}, "green": {"n1": -2}, "careful": -1}, {"code": {"n1": "x" * 9999}}):
        game.load_state(junk)
        assert game.get_state() == {}, junk


def test_unknown_and_broken_requests():
    assert "error" in h("dance") and "error" in json.loads(game.handle("{")) and "error" in json.loads(game.handle("[1]"))
    for request in ({"action": "level", "id": 4}, {"action": "swap", "token": "a", "option": 1}, {"action": "line", "key": 0, "option": "x"},
                    {"action": "edit", "code": 3}, {"action": "edit", "code": "x" * 5000}, {"action": "run", "code": 7}):
        assert json.loads(game.handle(json.dumps(request)))["ok"] is False, request


def test_a_fuzz_of_actions_never_breaks_the_state():
    rng = random.Random(7)
    codes = [lv["fix"] for lv in levels.ALL[:4]] + ["while True: pass", "def fuel_left(a, b):\n    return fuel_left(a, b)", "", "((("]
    for _ in range(400):
        action = rng.choice(("level", "edit", "run", "reset", "read", "swap", "line", "hint", "apply", "next", "open"))
        v = h(action, id=rng.choice(levels.ORDER), code=rng.choice(codes), test=rng.randrange(-1, 12), token=rng.randrange(8),
              option=rng.choice(["-", "//", "1", ">=", "and"]), key=0)
        assert "error" not in v
        state = game.get_state()
        game.load_state(json.loads(json.dumps(state)))
        assert game.get_state() == state
