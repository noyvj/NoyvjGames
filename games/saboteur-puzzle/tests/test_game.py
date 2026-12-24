"""The engine through `handle`: marking, naming, seals, hints, the contradiction check and difficulty."""

import json

import cases
import game
import notebook
from helpers import close, fresh, h, wrong_choice


def test_a_fresh_game_saves_nothing_and_opens_case_one():
    view = fresh()
    assert game.get_state() == {} and view["case"]["id"] == "c1n1" and view["intro"] is True
    assert len(view["case"]["crew"]) == 4 and view["case"]["rules"][1] == "Crew tell the truth."
    assert h("dismiss_intro")["intro"] is False


def test_the_game_never_marks_anything_itself():
    fresh()
    view = h("case", id="c5n8")
    assert all(s["mark"] == "" for s in view["case"]["statements"]) and all(p["mark"] == "" for p in view["case"]["crew"])
    assert view["case"]["check"]["message"] == ""


def test_a_wrong_name_shows_what_does_not_fit_and_costs_nothing_but_the_seal():
    fresh()
    data = cases.BY_ID["c1n1"]
    out = h("name", who=wrong_choice(data))
    assert not out["ok"] and out["case"]["wrong"].startswith("Not ") and any(s["wrong"] for s in out["case"]["statements"])
    out = h("name", who=data["answer"])
    assert out["ok"] and out["case"]["solved"] == 2 and out["case"]["seal"] == "Steady" and out["totals"]["cleared"] == 1
    assert out["case"]["result"]["names"] and out["case"]["result"]["reasons"]


def test_reopening_keeps_the_best_seal_and_allows_a_clean_one():
    fresh()
    data = cases.BY_ID["c1n1"]
    h("name", who=wrong_choice(data))
    h("name", who=wrong_choice(data))
    assert h("name", who=data["answer"])["case"]["seal"] == "Rough"
    assert not h("mark_crew", p=0, value="H")["ok"]
    h("reopen")
    assert h("name", who=data["answer"])["case"]["seal"] == "Clean"
    h("reopen")
    h("name", who=wrong_choice(data))
    out = h("name", who=data["answer"])
    assert out["case"]["seal"] == "Steady" and out["case"]["best"] == "Clean"


def test_difficulty_changes_only_the_medal_bar_and_help():
    seals = {}
    for level in ("easy", "normal", "hard"):
        h("reset", level=level)
        data = cases.BY_ID["c1n1"]
        h("name", who=wrong_choice(data))
        seals[level] = h("name", who=data["answer"])["case"]["seal"]
    assert seals == {"easy": "Clean", "normal": "Steady", "hard": "Steady"}
    assert game.seal_for(1, "hard", 2) == 2 and game.seal_for(1, "hard", 1) == 3 and game.seal_for(1, "normal", 3) == 3
    h("reset", level="easy")
    easy = h("case", id="c1n1")
    h("case", id="c1n1", level="normal")
    normal = h("open")
    assert any(s["clash"] for s in easy["case"]["statements"]) and not any(s["clash"] for s in normal["case"]["statements"])
    assert [s["text"] for s in easy["case"]["statements"]] == [s["text"] for s in normal["case"]["statements"]]
    h("open", level="normal")


def test_the_check_outlines_only_marks_that_cannot_all_be_right():
    fresh()
    data = cases.BY_ID["c1n1"]
    culprit = data["answer"][0]
    out = h("mark_crew", p=culprit, value="S")
    assert out["case"]["check"]["message"].startswith("Nothing")
    innocent = next(p for p in range(4) if p != culprit)
    out = h("mark_crew", p=innocent, value="S")
    assert sorted(out["case"]["check"]["bad"]) == sorted(["c%d" % culprit, "c%d" % innocent])     # only one saboteur
    assert [p["bad"] for p in out["case"]["crew"]].count(True) == 2
    hard = h("open", level="hard")["case"]["check"]
    assert hard["bad"] == [] and "cannot" in hard["message"]
    easy = h("open", level="easy")["case"]["check"]
    assert "marked Saboteur" in easy["message"]
    off = h("check", on=False, level="normal")["case"]["check"]
    assert off == {"on": False, "bad": [], "message": ""}
    h("check", on=True)
    assert h("clear_marks")["case"]["check"]["message"] == ""


def test_the_check_cannot_be_used_to_fish_for_the_answer():
    """Accusing any one person who could have been in the room, with nothing else marked, is never called a contradiction."""
    for case_id in cases.ORDER:
        data, probe = game.case_of(case_id)
        if data["log"] or len(data["answer"]) > 1:
            continue
        for p in range(len(data["crew"])):
            if probe.barred((p,)):
                continue
            marks = notebook.empty()
            marks["c"][str(p)] = "S"
            assert notebook.conflict(probe, marks) == [], (case_id, p)


def test_true_marks_on_the_real_world_are_never_called_a_contradiction():
    for case_id in cases.ORDER:
        data, probe = game.case_of(case_id)
        marks = notebook.empty()
        import statements
        for i, st in enumerate(data["statements"]):
            marks["s"][str(i)] = "T" if statements.truth(data, st[1:], data["world"], data["answer"]) else "F"
        for p in range(len(data["crew"])):
            marks["c"][str(p)] = "S" if p in data["answer"] else "L"
        for p, spots in enumerate(data["world"]):
            for s, room in enumerate(spots):
                marks["g"]["%d.%d.%d" % (p, s, room)] = 1
        assert notebook.conflict(probe, marks) == [], case_id


def test_the_hint_ladder_opens_one_step_at_a_time():
    fresh()
    first = h("hint")["case"]["hint"]
    assert first["rung"] == 1 and first["nudge"] and not first["hint"] and not first["answer"]
    assert h("hint")["case"]["hint"]["hint"]
    third = h("hint")["case"]["hint"]
    assert third["answer"][-1].startswith("That leaves only one choice")
    assert not h("hint")["ok"]


def test_bad_requests_never_break_anything():
    fresh()
    for request in ({"action": "case", "id": "c9n9"}, {"action": "case", "id": 7}, {"action": "name", "who": [99]}, {"action": "name", "who": "bo"},
                    {"action": "mark_statement", "i": 99, "value": "T"}, {"action": "mark_statement", "i": 0, "value": "maybe"},
                    {"action": "mark_crew", "p": True, "value": "H"}, {"action": "mark_cell", "p": 0, "s": 0, "r": 9, "value": 1},
                    {"action": "step", "by": 9}, {"action": "code", "code": "!!"}):
        out = json.loads(game.handle(json.dumps(request)))
        assert out["ok"] is False, request
    assert "error" in json.loads(game.handle("nonsense")) and "error" in json.loads(game.handle('{"action":"fly"}'))
    assert game.get_state() == {}


def test_two_saboteurs_need_two_different_names():
    fresh()
    h("case", id="c5n1")
    assert not h("name", who=[1, 1])["ok"]
    assert close("c5n1")["case"]["solved"] == 3


def test_endless_and_typed_codes():
    fresh()
    out = h("practice")
    assert out["case"]["endless"] and out["case"]["code"].startswith("SABOTEURPUZZ-")
    data = game.case_of(out["case"]["id"])[0]
    assert h("name", who=data["answer"])["totals"]["seeds"] == 1
    assert h("practice")["case"]["id"] != out["case"]["id"]
    assert h("code", code="k7f2q")["case"]["code"] == "SABOTEURPUZZ-K7F2Q"
