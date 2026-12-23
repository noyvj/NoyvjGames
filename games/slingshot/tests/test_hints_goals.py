"""The suggestion ladder (hints.py), the difficulty levels and the goals queue (goals.py): the ladder opens only on a press, one rung at a time, shows
only what the rung says, can finish EVERY mission on its own, and never changes a record, a budget or an achievement."""

import json

import game as game_module
import goals
import missions
import pytest


@pytest.fixture(autouse=True)
def fresh():
    game_module.handle(json.dumps({"action": "reset"}))
    game_module.handle(json.dumps({"action": "difficulty", "level": "normal"}))
    yield
    game_module.handle(json.dumps({"action": "reset"}))
    game_module.handle(json.dumps({"action": "difficulty", "level": "normal"}))


def do(**request):
    return json.loads(game_module.handle(json.dumps(request)))


def test_nothing_of_the_reference_plan_is_in_the_view_before_a_press_and_the_first_rung_asks_the_owners_question():
    v = do(action="pick", mission="c4m3")
    assert v["hint"] is None and v["hint_ui"]["next"] == 1 and v["hint_ui"]["label"] == "Would you like a suggestion?"
    assert v["hint_ui"]["confirm"] is False and v["hint_ui"]["can_use"] is False and v["tally"]["hints"] == 0


def test_the_rungs_open_one_at_a_time_and_each_shows_only_its_own_part():
    do(action="pick", mission="c4m3")
    v = do(action="hint")
    h = v["hint"]
    assert h["rung"] == 1 and h["nudge"] and h["detail"] == "" and h["ghost"] is None and h["plan"] is None and h["answer"] == ""
    v = do(action="hint")
    h = v["hint"]
    assert h["rung"] == 2 and h["detail"] and h["ghost"]["dv"] == missions.BY_ID["c4m3"]["ref"]["burns"][0]["dv"] and h["plan"] is None
    v = do(action="hint")                       # the answer rung asks first on Normal
    assert v["ok"] is False and v["hint"]["rung"] == 2 and "confirm" in v["message"]
    v = do(action="hint", confirm=True)
    h = v["hint"]
    assert h["rung"] == 3 and h["plan"]["burns"] and h["plan"]["x"] and h["answer"] and h["can_use"] and v["hint_ui"]["next"] == 0
    assert v["tally"]["hints"] == 3


def test_the_nudge_rounds_the_time_and_names_the_body_without_giving_the_numbers():
    do(action="pick", mission="c4m1")
    nudge = do(action="hint")["hint"]["nudge"]
    ref = missions.BY_ID["c4m1"]["ref"]["burns"][0]
    assert "Jupiter" in nudge and "day" in nudge and "%.3f" % ref["dv"] not in nudge


def test_an_assist_mission_nudge_names_the_planet_to_pass_first():
    do(action="pick", mission="c3m5")
    assert "Venus" in do(action="hint")["hint"]["nudge"]


def test_use_it_puts_the_suggested_plan_in_the_plan_as_one_undo_step_and_flying_it_is_still_the_players_to_press():
    do(action="pick", mission="c1m2")
    do(action="hint")
    do(action="hint")
    do(action="hint", confirm=True)
    v = do(action="hint_use")
    ref = missions.BY_ID["c1m2"]["ref"]
    assert [b["dv"] for b in v["plan"]["burns"]] == [b["dv"] for b in ref["burns"]] and v["totals"]["done"] == 0 and v["can_undo"]
    assert do(action="undo")["plan"]["burns"] == []
    assert do(action="hint_use")["ok"] is True


def test_use_it_before_the_answer_rung_is_refused():
    do(action="pick", mission="c1m1")
    v = do(action="hint_use")
    assert v["ok"] is False and v["plan"]["burns"] == []


@pytest.mark.parametrize("mid", missions.ORDER)
def test_the_ladder_alone_finishes_every_mission(mid):
    do(action="pick", mission=mid)
    do(action="hint")
    do(action="hint")
    do(action="hint", confirm=True)
    do(action="hint_use")
    v = do(action="fly")
    assert v["just"] is not None and v["just"]["first"] is True and v["totals"]["done"] == 1 and v["flight"]["outcome"] == "success"


def test_easy_opens_two_rungs_at_once_with_no_question_and_hard_has_no_answer_step():
    do(action="difficulty", level="easy")
    do(action="pick", mission="c1m1")
    ui = do(action="open")["hint_ui"]
    assert ui["opens_two"] is True
    v = do(action="hint")
    assert v["hint"]["rung"] == 2 and v["hint"]["ghost"] and v["tally"]["hints"] == 1
    v = do(action="hint")
    assert v["ok"] is True and v["hint"]["rung"] == 3
    do(action="difficulty", level="hard")
    do(action="pick", mission="c1m2")
    do(action="hint")
    v = do(action="hint")
    assert v["hint"]["rung"] == 2 and v["hint_ui"]["next"] == 0 and v["hint_ui"]["limit"] is True
    v = do(action="hint")
    assert v["ok"] is False and v["hint"]["plan"] is None


def test_a_bad_difficulty_is_refused_and_the_level_is_never_saved():
    assert do(action="difficulty", level="nightmare")["ok"] is False
    do(action="difficulty", level="hard")
    assert "difficulty" not in json.dumps(game_module.get_state())


def test_the_level_changes_only_how_the_ladder_opens_never_a_record_or_a_goal():
    totals = {}
    for level in ("easy", "normal", "hard"):
        do(action="reset")
        do(action="difficulty", level=level)
        for mid in ("c1m1", "c1m2"):
            do(action="pick", mission=mid)
            ref = missions.BY_ID[mid]["ref"]
            for b in ref["burns"]:
                do(action="burn_add", **b)
            for body, dv in ref["pass"].items():
                do(action="pass_set", body=body, dv=dv)
            do(action="fly")
        v = do(action="open")
        totals[level] = (v["totals"]["done"], v["totals"]["saved"], [g["id"] for g in v["goals"][:3]], v["achievements"])
    assert totals["easy"] == totals["normal"] == totals["hard"]


def test_the_ladder_clears_when_the_mission_changes_and_is_never_saved_but_the_highest_rung_is():
    do(action="pick", mission="c1m1")
    do(action="hint")
    do(action="hint")
    assert do(action="open")["hint"]["rung"] == 2
    assert do(action="pick", mission="c1m2")["hint"] is None
    state = game_module.get_state()
    assert state["hints"] == {"c1m1": 2} and state["tally"]["hints"] == 2
    game_module.load_state(json.loads(json.dumps(state)))
    v = do(action="open")
    assert v["hint"] is None and v["tally"]["hints"] == 2 and game_module.get_state()["hints"] == {"c1m1": 2}


def test_a_rung_asked_after_the_mission_is_done_is_counted_but_not_recorded_against_it():
    do(action="pick", mission="c1m1")
    ref = missions.BY_ID["c1m1"]["ref"]
    do(action="burn_add", **ref["burns"][0])
    do(action="fly")
    do(action="hint")
    state = game_module.get_state()
    assert state["tally"]["hints"] == 1 and "hints" not in state


def test_junk_in_the_saved_hint_record_is_dropped():
    game_module.load_state({"hints": {"c1m1": 9, "c1m2": 2, "nope": 1, "c1m3": "x", "c1m4": True}})
    assert game_module.get_state()["hints"] == {"c1m2": 2}


def test_the_ghost_of_the_first_burn_sits_where_wren_is_at_that_moment():
    do(action="pick", mission="c1m1")
    do(action="hint")
    ghost = do(action="hint")["hint"]["ghost"]
    ref = missions.BY_ID["c1m1"]["ref"]["burns"][0]
    v = do(action="burn_add", **ref)
    burn = v["flight"]["burns"][0]
    assert (ghost["x"], ghost["y"]) == (burn["x"], burn["y"]) and ghost["t"] == ref["t"]


# ---- goals -------------------------------------------------------------------------------------------------------
def test_the_first_three_goals_are_unfinished_a_mix_of_kinds_and_every_goal_has_numbers():
    v = do(action="open")
    top = v["goals"][:3]
    assert len(top) == 3 and not any(g["done"] for g in top)
    assert len({g["id"].split("-")[0] for g in top}) == 3
    for g in v["goals"]:
        assert 0 <= g["current"] <= g["target"] and g["label"]
    assert len({g["id"] for g in v["goals"]}) == len(v["goals"])


def test_goals_only_go_up_and_a_finished_one_moves_to_the_back_of_the_queue():
    do(action="pick", mission="c1m1")
    ref = missions.BY_ID["c1m1"]["ref"]
    do(action="burn_add", **ref["burns"][0])
    for _ in range(9):
        do(action="fly")
    v = do(action="fly")
    ids = [g["id"] for g in v["goals"]]
    assert v["tally"]["flights"] == 10 and "flights-10" in ids
    done = [g for g in v["goals"] if g["done"]]
    assert done and ids.index("flights-10") >= len(ids) - len(done)


def test_goal_targets_match_the_real_content_sizes():
    q = goals.queue({}, {})
    by_id = {g["id"]: g for g in q}
    assert by_id["all-4"]["target"] == 7 and by_id["done-36"]["target"] == 36 and by_id["some-2"]["target"] == 5
