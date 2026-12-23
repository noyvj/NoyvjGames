"""Milestone 4: the suggestion ladder, the goals strip, set-aside examples, the groups of the Fair Treatment lessons and the shelf setting."""

import json
import re

import pytest

import game as game_module
import goals
import hints
import lessons
import why


@pytest.fixture(autouse=True)
def fresh():
    game_module.handle(json.dumps({"action": "reset"}))
    yield
    game_module.handle(json.dumps({"action": "options", "fair": True}))
    game_module.handle(json.dumps({"action": "reset"}))


def do(**request):
    return json.loads(game_module.handle(json.dumps(request)))


def fair_lessons():
    return lessons.SHELVES[4]["lessons"]


def open_all_shelves():
    """Load a save in which every lesson before the shelf under test is cleared, so the shelf is open."""
    cleared = {les["id"]: les["best"] for s in range(4) for les in lessons.SHELVES[s]["lessons"][:5]}
    game_module.load_state({"schema": 1, "cleared": cleared})


# ---- the ladder --------------------------------------------------------------------------------------------------------------------
def test_a_fresh_ladder_shows_nothing_and_the_first_rung_asks_would_you_like_a_suggestion():
    v = do(action="open")
    assert v["hint"] is None and v["hint_ui"]["next"] == 1 and v["hint_ui"]["label"] == "Would you like a suggestion?"
    assert "nudge" not in json.dumps(v["hint"]) and v["totals"]["hints"] == 0


def test_the_three_rungs_open_one_press_at_a_time_and_the_answer_needs_a_confirmation():
    do(action="pick", lesson="friendly-signals")
    v = do(action="hint")
    assert v["ok"] and v["hint"]["rung"] == 1 and v["hint"]["nudge"] and v["hint"]["hint"] == "" and v["hint"]["answer"] == "" and v["hint"]["mark"] is None
    assert v["hint_ui"]["label"] == "Another hint" and v["totals"]["hints"] == 1
    v = do(action="hint")
    assert v["hint"]["rung"] == 2 and v["hint"]["hint"] and v["hint"]["mark"] == {"feature": "pulses", "turn": "on"} and v["hint"]["answer"] == ""
    refused = do(action="hint")
    assert not refused["ok"] and refused["hint"]["rung"] == 2 and refused["totals"]["hints"] == 2           # no confirm, no answer
    v = do(action="hint", confirm=True)
    assert v["hint"]["rung"] == 3 and "Pulses" in v["hint"]["answer"] and v["hint"]["can_apply"] and v["totals"]["hints"] == 3
    assert not do(action="hint", confirm=True)["ok"] and v["hint_ui"]["next"] == 0


def test_the_nudge_names_no_feature_and_no_case():
    for les in lessons.ALL:
        for on in (set(les["start"]), set(les["fids"]), set(les["best"])):
            text = hints.nudge_text(les, on, set())
            for f in les["features"]:
                assert not re.search(r"\b%s\b" % re.escape(f["label"].lower()), text.lower()), (les["id"], f["label"])
            assert not any(c["id"] in text.split() for c in les["train_cases"]) and len(text) < 220


def test_asking_changes_nothing_but_the_hint_count():
    open_all_shelves()
    before = json.dumps(game_module.get_state())
    for _ in range(2):
        do(action="hint")
    do(action="hint", confirm=True)
    after = game_module.get_state()
    assert after["tally"] == {"hints": 3} and {k: v for k, v in after.items() if k != "tally"} == {k: v for k, v in json.loads(before).items() if k != "tally"}


def test_any_change_throws_the_ladder_away_and_the_next_press_starts_at_the_nudge():
    do(action="pick", lesson="friendly-signals")
    do(action="hint")
    do(action="hint")
    v = do(action="toggle", feature="pulses")
    assert v["hint"] is None and v["hint_ui"]["next"] == 1 and v["totals"]["hints"] == 2
    do(action="hint")
    v = do(action="pick", lesson="ripe-crates")
    assert v["hint"] is None


def test_the_apply_button_sets_the_best_switches_and_only_after_the_answer_was_shown():
    do(action="pick", lesson="friendly-signals")
    assert not do(action="hint_apply")["ok"]
    do(action="hint")
    do(action="hint")
    assert not do(action="hint_apply")["ok"]
    do(action="hint", confirm=True)
    v = do(action="hint_apply")
    assert v["ok"] and [f["id"] for f in v["lesson"]["features"] if f["on"]] == ["pulses"] and v["hint"] is None
    do(action="train")
    assert do(action="test")["lesson"]["cleared"]


def test_a_lesson_already_set_has_nothing_to_apply():
    do(action="pick", lesson="friendly-signals")
    do(action="toggle", feature="gap")
    do(action="toggle", feature="pulses")
    for _ in range(2):
        do(action="hint")
    v = do(action="hint", confirm=True)
    assert "already set" in v["hint"]["answer"] and not v["hint"]["can_apply"]


def _follow(lid):
    """Do exactly what the hints say, one after another, then train and test."""
    do(action="pick", lesson=lid)
    for _ in range(10):
        do(action="hint")
        v = do(action="hint")
        mark = v["hint"]["mark"]
        if mark is None:
            break
        if "feature" in mark:
            do(action="toggle", feature=mark["feature"])
        else:
            do(action="aside", case=mark["case"])
    do(action="train")
    return do(action="test")


@pytest.mark.parametrize("lid", lessons.ORDER)
def test_following_the_hints_one_at_a_time_always_clears_the_lesson_with_the_best_features(lid):
    open_all_shelves()
    v = _follow(lid)
    assert v["lesson"]["cleared"] and v["lesson"]["best_mark"], lid


def test_the_hint_marks_a_switch_to_turn_off_when_a_shortcut_is_on_and_names_the_shortcut_first():
    les = lessons.BY_ID["east-dock"]
    words, mark = hints.hint_pick(les, set(les["fids"]), set())
    assert mark == {"feature": "dock", "turn": "off"} and words == "Switch off Dock."
    assert hints.hint_pick(les, set(les["best"]), set())[1] is None


def test_for_a_log_with_wrong_answers_the_hint_names_one_training_case_and_the_answer_names_both():
    les = lessons.BY_ID["sample-log"]
    words, mark = hints.hint_pick(les, set(les["best"]), set())
    first = les["train_cases"][les["mislabelled"][0]]
    assert mark == {"case": first["id"]} and first["name"] in words
    answer, can = hints.answer_text(les, set(les["best"]), set())
    assert can and all(les["train_cases"][i]["name"] in answer for i in les["mislabelled"])
    assert hints.situation(les, set(les["best"]), {c["id"] for c in (les["train_cases"][i] for i in les["mislabelled"])})[2] == []


# ---- setting examples aside ----------------------------------------------------------------------------------------------------------
def test_only_a_log_with_wrong_answers_lets_you_set_examples_aside():
    open_all_shelves()
    v = do(action="pick", lesson="sample-log")
    assert v["lesson"]["can_aside"] and v["lesson"]["aside"] == [] and v["lesson"]["aside_max"] == 4
    assert not do(action="aside", case="nope")["ok"] and not do(action="aside", case=3)["ok"]
    do(action="pick", lesson="ripe-crates")
    v = do(action="aside", case="T1")
    assert not v["ok"] and not v["lesson"]["can_aside"]


def test_setting_aside_throws_the_tree_away_and_puts_back_with_a_second_press():
    open_all_shelves()
    do(action="pick", lesson="valve-log")
    do(action="train")
    v = do(action="aside", case="T3")
    assert v["ok"] and v["lesson"]["aside"] == ["T3"] and not v["lesson"]["trained"] and v["lesson"]["train"][2]["aside"] and not v["lesson"]["at_start"]
    v = do(action="train")
    assert v["lesson"]["train_score"]["total"] == len(v["lesson"]["train"]) - 1
    v = do(action="aside", case="T3")
    assert v["lesson"]["aside"] == [] and not v["lesson"]["train"][2]["aside"] and v["lesson"]["at_start"]


def test_at_most_four_examples_can_be_set_aside_at_once():
    open_all_shelves()
    do(action="pick", lesson="meal-log")
    for i in range(1, 5):
        assert do(action="aside", case="T%d" % i)["ok"]
    v = do(action="aside", case="T5")
    assert not v["ok"] and "At most 4" in v["message"] and len(v["lesson"]["aside"]) == 4


def test_a_mislabelled_lesson_clears_only_after_the_wrong_examples_are_set_aside():
    open_all_shelves()
    les = lessons.BY_ID["sample-log"]
    do(action="pick", lesson=les["id"])
    for f in do(action="open")["lesson"]["features"]:
        if f["on"] != (f["id"] in les["best"]):
            do(action="toggle", feature=f["id"])
    do(action="train")
    v = do(action="test")
    assert not v["lesson"]["cleared"] and not v["lesson"]["result"]["passed"]
    wrong = [c for c in v["lesson"]["result"]["cases"] if not c["right"]]
    v = do(action="why", case=wrong[0]["id"])
    assert v["lesson"]["why"]["category"] == "mislabelled" or v["lesson"]["why"]["category"] == "too_few"
    for i in les["mislabelled"]:
        do(action="aside", case=les["train_cases"][i]["id"])
    do(action="train")
    assert do(action="test")["lesson"]["cleared"]


def test_the_why_panel_offers_neighbours_that_can_be_set_aside():
    open_all_shelves()
    les = lessons.BY_ID["sample-log"]
    do(action="pick", lesson=les["id"])
    for f in do(action="open")["lesson"]["features"]:
        if f["on"] != (f["id"] in les["best"]):
            do(action="toggle", feature=f["id"])
    do(action="train")
    wrong = [c for c in do(action="test")["lesson"]["result"]["cases"] if not c["right"]]
    found = []
    for c in wrong:
        found += do(action="why", case=c["id"])["lesson"]["why"]["neighbours"]
    assert found and all(n["id"].startswith("T") for n in found)
    assert {les["train_cases"][i]["id"] for i in les["mislabelled"]} & {n["id"] for n in found}      # the wrong entries do show up among the look-alikes


def test_the_set_aside_examples_are_saved_checked_and_loaded_back():
    open_all_shelves()
    do(action="pick", lesson="valve-log")
    do(action="aside", case="T2")
    do(action="aside", case="T7")
    state = json.loads(json.dumps(game_module.get_state()))
    assert state["aside"] == {"valve-log": ["T2", "T7"]}
    game_module.handle(json.dumps({"action": "reset"}))
    assert "aside" not in game_module.get_state()
    game_module.load_state(state)
    assert do(action="open")["lesson"]["aside"] == ["T2", "T7"]
    bad = dict(state, aside={"valve-log": ["T1", "zzz", "T1", "T2", "T3", "T4", "T5", "T6"], "ripe-crates": ["T1"], "meal-log": "x", "nope": ["T1"]})
    game_module.load_state(bad)
    assert game_module.get_state()["aside"] == {"valve-log": ["T1", "T2", "T3", "T4"]}      # unknown ids, repeats and the fifth are dropped; a lesson with no log is ignored
    for junk in ("x", [], {"valve-log": 3}):
        game_module.load_state(dict(state, aside=junk))
        assert "aside" not in game_module.get_state()


def test_the_start_over_button_and_switches_as_at_the_start_put_every_example_back():
    open_all_shelves()
    do(action="pick", lesson="valve-log")
    do(action="aside", case="T2")
    assert do(action="reset_switches")["lesson"]["aside"] == []


# ---- groups -----------------------------------------------------------------------------------------------------------------------------------------
def test_a_lesson_with_groups_shows_who_is_in_the_training_table_and_how_each_group_did():
    open_all_shelves()
    v = do(action="pick", lesson="airlock-passes")
    les = v["lesson"]
    assert les["groups"] == ["Ridge deck", "Deep deck"] and sum(g["n"] for g in les["train_groups"]) == len(les["train"])
    assert les["train_groups"][1]["n"] < les["train_groups"][0]["n"] and all(c["group"] in les["groups"] for c in les["train"])
    do(action="train")
    r = do(action="test")["lesson"]["result"]
    assert [g["name"] for g in r["groups"]] == les["groups"] and sum(g["total"] for g in r["groups"]) == 20
    big, small = r["groups"]
    assert big["right"] == big["total"] and small["right"] < small["total"] and not r["passed"]      # right for the big group, wrong for the small one
    assert {c["group"] for c in r["cases"]} == set(les["groups"])


def test_a_lesson_without_groups_has_no_group_lines():
    do(action="train")
    v = do(action="test")
    assert v["lesson"]["groups"] == [] and "groups" not in v["lesson"]["result"] and all(c["group"] == "" for c in v["lesson"]["train"])


def test_the_group_lessons_are_fixed_by_switching_the_group_feature_on():
    open_all_shelves()
    do(action="pick", lesson="suit-heat")
    v = do(action="open")
    assert [f["id"] for f in v["lesson"]["features"] if f["on"]] == ["heat", "number"]
    do(action="train")
    wrong = [c for c in do(action="test")["lesson"]["result"]["cases"] if not c["right"]]
    assert wrong and why.categorise(lessons.BY_ID["suit-heat"], {"heat", "number"}, next(c for c in lessons.BY_ID["suit-heat"]["test_cases"] if c["id"] == wrong[0]["id"])) == "missing"
    do(action="toggle", feature="deck")
    do(action="toggle", feature="number")
    do(action="train")
    assert do(action="test")["lesson"]["cleared"]


# ---- the Fair Treatment setting ---------------------------------------------------------------------------------------------------------
def test_switching_the_fair_treatment_shelf_off_hides_it_without_losing_anything():
    open_all_shelves()
    fair = fair_lessons()
    do(action="pick", lesson=fair[0]["id"])
    v = do(action="options", fair=False)
    assert v["options"] == {"fair": False} and v["shelves"][4]["off"] and v["lesson"]["shelf_index"] != 4
    assert v["totals"]["lessons"] == 32 and v["totals"]["cleared"] == 20
    assert not do(action="pick", lesson=fair[0]["id"])["ok"] and "switched off" in do(action="pick", lesson=fair[0]["id"])["message"]
    for _ in range(40):
        assert do(action="next").get("lesson", {}).get("shelf_index") != 4
    v = do(action="options", fair=True)
    assert v["options"] == {"fair": True} and not v["shelves"][4]["off"] and v["totals"]["lessons"] == 40
    assert do(action="pick", lesson=fair[0]["id"])["ok"]
    assert do(action="options", fair="no")["options"] == {"fair": True}                  # anything but a real true or false is ignored


def test_start_over_keeps_the_shelf_setting():
    do(action="options", fair=False)
    assert do(action="reset")["options"] == {"fair": False}


# ---- goals -----------------------------------------------------------------------------------------------------------------------------------------
def test_there_are_always_at_least_three_goals_to_show_and_none_is_done_in_a_fresh_game():
    v = do(action="open")
    todo = [g for g in v["goals"] if not g["done"]]
    assert len(todo) >= 3 and [g["id"] for g in todo[:3]] == ["open-two", "whys-5", "finish-basics"]
    for g in v["goals"]:
        assert g["label"] and g["target"] >= 1 and 0 <= g["current"] <= g["target"] and len({x["id"] for x in v["goals"]}) == len(v["goals"])


def test_goals_only_ever_move_forward_as_lessons_are_cleared():
    cleared = {}
    previous = 0
    for s in range(5):
        for les in lessons.SHELVES[s]["lessons"]:
            cleared[les["id"]] = les["best"]
            q = goals.queue(cleared, 0, 0, 0)
            done = sum(1 for g in q if g["done"])
            assert done >= previous
            previous = done
    q = goals.queue(cleared, 100, 5, 300)
    assert all(g["done"] for g in q) and q[0]["target"] >= 1


def test_the_goals_ignore_a_switched_off_shelf():
    full = {les["id"]: les["best"] for s in range(5) for les in lessons.SHELVES[s]["lessons"]}
    labels = [g["label"] for g in goals.queue(full, 0, 0, 0, fair_on=False)]
    assert "Clear all 32 lessons" in labels and not any("Fair Treatment" in x for x in labels)
    assert "Clear all 40 lessons" in [g["label"] for g in goals.queue(full, 0, 0, 0)]


def test_a_why_a_train_and_a_hint_move_the_goals_and_stats():
    do(action="pick", lesson="friendly-signals")
    do(action="train")
    test = do(action="test")
    wrong = [c for c in test["lesson"]["result"]["cases"] if not c["right"]][0]
    v = do(action="why", case=wrong["id"])
    by = {g["id"]: g for g in v["goals"]}
    assert by["whys-5"]["current"] == 1 and v["totals"]["whys"] == 1 and v["totals"]["trains"] == 1
    assert by["trains-25"]["current"] == 1 and by["notebook"]["current"] == 1
