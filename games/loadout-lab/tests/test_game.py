"""The actions: fitting, running, filing, Broken stamps, chapters opening, hints and the difficulty."""

import calc
import challenges
import game
import hints
from helpers import fit, fresh, h, pass_challenge, run


def test_a_pass_is_filed_once():
    fresh()
    answer = hints.answer(challenges.BY_ID["c1w1"])
    first = run("c1w1", answer)
    again = h("run")
    assert first["message"].startswith("Pass! New build filed: 1 of") and "already" in again["message"]
    assert first["totals"]["passed"] == 1 and again["totals"]["builds"] == 1 and again["totals"]["runs"] == 2
    assert again["challenge"]["best_mass"] == challenges.BY_ID["c1w1"]["par"]


def test_a_miss_says_which_line_and_costs_nothing():
    fresh()
    view = run("c1w1", "0000")
    assert view["ok"] and view["message"].startswith("Not yet:") and "needs" in view["message"] and view["totals"]["passed"] == 0


def test_running_needs_all_four_slots():
    fresh()
    h("fit", slot=0, part=1)
    view = h("run")
    assert not view["ok"] and view["totals"]["runs"] == 0 and view["totals"]["parts"] == 0


def test_the_broken_build_stamps_once_and_need_not_pass():
    fresh()
    broken = challenges.BY_ID["c1w1"]["broken"]
    view = run("c1w1", broken)
    assert "BROKEN!" in view["message"] and view["totals"]["broken"] == 1 and view["totals"]["passed"] == 0
    assert view["challenge"]["stamped"] and view["challenge"]["broken_name"]
    assert h("run")["totals"]["broken"] == 1


def test_bad_requests_are_refused_politely():
    fresh()
    for request in ({"slot": 4, "part": 0}, {"slot": 0, "part": 6}, {"slot": True, "part": 0}, {"slot": 0}):
        assert not h("fit", **request)["ok"]
    assert not h("challenge", id="zz")["ok"] and not h("step", by=0)["ok"] and not h("load", code="0000")["ok"] and not h("build")["ok"]
    assert "error" in h("dance") and "error" in __import__("json").loads(game.handle("not json"))


def test_a_chapter_opens_after_five_passes():
    fresh()
    assert not h("challenge", id="c2w1")["ok"]
    for n in range(1, 5):
        view = pass_challenge("c1w%d" % n)
    assert not view["chapters"][1]["open"]
    view = pass_challenge("c1w5")
    assert view["chapters"][1]["open"] and "A new shelf is open: Heat and Haul." in view["message"]
    assert h("challenge", id="c2w8")["ok"]


def test_step_and_next_walk_the_open_jobs():
    fresh()
    assert h("step", by=-1)["challenge"]["id"] == "c1w8"
    assert h("step", by=1)["challenge"]["id"] == "c1w1"
    pass_challenge("c1w2")
    h("challenge", id="c1w1")
    assert h("next")["challenge"]["id"] == "c1w3"


def test_the_bench_is_kept_for_each_job():
    fresh()
    fit("12--")
    h("challenge", id="c1w2")
    assert h("open")["challenge"]["code"] == "----"
    assert h("challenge", id="c1w1")["challenge"]["code"] == "12--"
    assert h("clear")["challenge"]["code"] == "----" and not h("clear")["ok"]


def test_the_ladder_gives_a_nudge_then_one_part_then_a_passing_build():
    fresh()
    one = h("hint")["challenge"]["hint"]
    assert one["nudge"].startswith("Start with") and not one["hint"] and not one["answer"]
    two = h("hint")["challenge"]["hint"]
    assert two["ghost"] and two["hint"] and not two["answer"]
    three = h("hint")["challenge"]["hint"]
    assert three["answer"].endswith("pass.")
    assert not h("hint")["ok"]
    h("build")
    assert h("run")["totals"]["passed"] == 1


def test_every_hint_is_right_for_every_challenge():
    for cid, data in challenges.BY_ID.items():
        code = hints.answer(data)
        assert calc.meets(calc.table(data["rig"])[code], data["req"]), cid
        slot, part = hints.hint_part(data, "----")
        assert code[slot] == str(part), cid
        assert hints.nudge(data) and "brief" in hints.broken_clue(data), cid


def test_the_clue_is_separate_and_free():
    fresh()
    view = h("clue")
    assert view["challenge"]["clue"].startswith("Somewhere on this bench") and view["challenge"]["hint"]["rung"] == 0


def test_a_filed_build_can_be_put_back():
    fresh()
    pass_challenge("c1w1")
    code = h("open")["challenge"]["code"]
    h("clear")
    assert h("load", code=code)["challenge"]["code"] == code


def test_difficulty_changes_the_help_and_never_the_rules():
    fresh("easy")
    view = fit("0000")
    assert view["challenge"]["swaps"][0][0] == view["challenge"]["stats"]["haul"]
    fresh("normal")
    assert fit("0000")["challenge"]["swaps"] is None
    fresh("hard")
    view = fit("0000")
    assert view["challenge"]["stats"] is None and view["challenge"]["req"][0]["ok"] is None and view["challenge"]["why"] == []
    view = h("run")
    assert view["challenge"]["stats"] and view["challenge"]["why"]
    assert h("fit", slot=0, part=1)["challenge"]["stats"] is None
    assert h("difficulty", level="silly")["difficulty"] == "hard"
    h("difficulty", level="normal")


def test_reset_keeps_the_difficulty():
    fresh("easy")
    pass_challenge("c1w1")
    assert h("reset")["difficulty"] == "easy" and game.get_state() == {}
