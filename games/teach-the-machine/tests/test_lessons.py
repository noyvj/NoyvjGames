"""The proofs: every lesson can be cleared, choosing features matters, the stored best set is a fact, and the tables are what the tool wrote."""

import re
from pathlib import Path

import pytest

import build_lessons
import learner
import lesson_specs
import lessonkit
import lessons
import subsets

GAME_DIR = Path(__file__).resolve().parent.parent
SCORES = {les["id"]: subsets.all_scores(les, drop=les["mislabelled"]) for les in lessons.ALL}   # every set of switches for every lesson, tried once
# (for a lesson whose log holds wrong answers the proofs use the table without them; FULL has the table as the player first sees it)
FULL = {les["id"]: subsets.all_scores(les) for les in lessons.ALL if les["mislabelled"]}
ALL_IDS = [les["id"] for les in lessons.ALL]


def test_five_shelves_of_eight():
    assert [len(s["lessons"]) for s in lessons.SHELVES] == [8, 8, 8, 8, 8]
    assert [s["name"] for s in lessons.SHELVES][3:] == ["Shortcuts", "Fair Treatment"] and lessons.FAIR_SHELF == 4
    assert lessons.TOTAL == 40 and len(set(ALL_IDS)) == 40
    assert len({les["title"] for les in lessons.ALL}) == 40
    kinds = ["basic"] * 8 + ["two"] * 8 + ["distract"] * 8 + ["shortcut"] * 8 + ["fair"] * 3 + ["group"] * 2 + ["mislabel"] * 3
    assert [les["kind"] for les in lessons.ALL] == kinds


def test_gating_opens_the_next_shelf_at_five():
    cleared = {}
    assert lessons.shelf_open(cleared, 0) and not lessons.shelf_open(cleared, 1) and not lessons.shelf_open(cleared, 2)
    for i, les in enumerate(lessons.SHELVES[0]["lessons"][:5]):
        assert not lessons.shelf_open(cleared, 1) or i == 5
        cleared[les["id"]] = les["best"]
    assert lessons.shelf_open(cleared, 1) and not lessons.shelf_open(cleared, 2)
    assert lessons.shelf_need(1) == 5 and lessons.shelf_need(0) == 0
    for les in lessons.SHELVES[1]["lessons"][:5]:
        cleared[les["id"]] = les["best"]
    assert lessons.shelf_open(cleared, 2) and not lessons.shelf_open(cleared, 3)
    for s in (2, 3):
        for les in lessons.SHELVES[s]["lessons"][:5]:
            cleared[les["id"]] = les["best"]
    assert lessons.shelf_open(cleared, 3) and lessons.shelf_open(cleared, 4)


@pytest.mark.parametrize("lid", ALL_IDS)
def test_the_tables_are_well_formed(lid):
    les = lessons.BY_ID[lid]
    assert 2 <= len(les["features"]) <= 8                     # at most 8 features, so at most 256 sets of switches
    assert len(les["bins"]) in (2, 3) and len(les["test"]) == 20 and len(les["train"]) >= 12 and len(les["train"]) <= 28
    assert les["target"] == 90 and les["need"] == 18
    assert len({f["id"] for f in les["features"]}) == len(les["features"])
    names = [c["name"] for c in les["train_cases"] + les["test_cases"]]
    assert len(set(names)) == len(names)
    for c in les["train_cases"] + les["test_cases"]:
        assert 0 <= c["label"] < len(les["bins"])
        for f in les["features"]:
            v = c["v"][f["id"]]
            if f["kind"] == "yes_no":
                assert v in (0, 1)
            elif f["kind"] == "number":
                assert isinstance(v, int) and f["lo"] <= v <= f["hi"]
            else:
                assert v in f["values"]
    for rows, floor in ((les["train_cases"], 0.25), (les["test_cases"], 0.25)):
        for b in range(len(les["bins"])):
            share = sum(1 for c in rows if c["label"] == b) / float(len(rows))
            assert share >= (floor if len(les["bins"]) == 2 else 0.15) - 1e-9
    assert set(les["needs"]) <= set(les["fids"]) and set(les["best"]) <= set(les["fids"]) and set(les["start"]) <= set(les["fids"])
    assert les["task"] and les["learned"] and les["title"]


@pytest.mark.parametrize("lid", ALL_IDS)
def test_the_stored_best_set_is_the_proved_best_and_clears_the_lesson(lid):
    les = lessons.BY_ID[lid]
    best, score = subsets.best_set(les, SCORES[lid])
    assert list(best) == les["best"] and score == les["best_score"]
    assert score >= les["need"]
    assert set(les["best"]) == set(les["needs"])                  # the best set is exactly the features the rule needs
    assert len(SCORES[lid]) == 2 ** len(les["fids"])            # all subsets were tried, the empty one included
    assert max(SCORES[lid].values()) == score


@pytest.mark.parametrize("lid", ALL_IDS)
def test_choosing_features_matters(lid):
    les = lessons.BY_ID[lid]
    scores = SCORES[lid]
    need = les["need"]
    start = tuple(f for f in les["fids"] if f in les["start"])
    if les["kind"] == "basic":
        if les["gentle"]:
            assert scores[tuple(les["fids"])] >= need
        else:
            assert scores[start] < need
    elif les["kind"] == "two":
        assert all(scores[(f,)] < need for f in les["fids"])    # no single feature is enough
        assert scores[start] < need
    elif les["kind"] == "distract":
        assert tuple(les["start"]) == tuple(les["fids"])          # these lessons start with every switch on ...
        assert scores[tuple(les["fids"])] < need                # ... and that does NOT clear them
    elif les["kind"] in ("shortcut", "fair"):
        assert tuple(les["start"]) == tuple(les["fids"]) and scores[tuple(les["fids"])] < need
        assert les["shortcuts"] and all(scores[(f,)] < need for f in les["shortcuts"])    # the shortcut alone is no answer either
    elif les["kind"] == "group":
        assert scores[start] < need and all(scores[(f,)] < need for f in les["fids"])
        assert set(les["needs"]) - set(les["start"]) == {"deck"}   # the group feature is the one that starts switched off
    else:
        assert les["kind"] == "mislabel" and max(FULL[lid].values()) < need      # no set of switches clears it until the wrong examples are set aside
    assert scores[()] < need                                   # saying the same thing every time never clears a lesson


def test_only_the_first_two_lessons_clear_with_the_starting_switches():
    gentle = [les["id"] for les in lessons.ALL if FULL.get(les["id"], SCORES[les["id"]])[tuple(f for f in les["fids"] if f in les["start"])] >= les["need"]]
    assert gentle == ["ripe-crates", "safe-doors"]


def test_the_golden_tree_and_proofs_for_mislabelled_lessons_use_the_table_without_the_wrong_examples():
    for les in lessons.ALL:
        if les["kind"] != "mislabel":
            assert les["mislabelled"] == [] and not les["can_aside"]
            continue
        assert len(les["mislabelled"]) == 2 and les["can_aside"]
        assert all(les["train_cases"][i]["group"] == 1 for i in les["mislabelled"])        # the wrong entries are the small group's
        assert lessonkit.score(les, set(les["best"]), drop=les["mislabelled"])[0] >= les["need"] > lessonkit.score(les, set(les["best"]))[0]


def test_every_fair_treatment_lesson_has_two_groups_and_a_thin_small_group_in_training():
    for les in lessons.SHELVES[4]["lessons"]:
        assert les["groups"] == ["Ridge deck", "Deep deck"]
        small = sum(1 for c in les["train_cases"] if c["group"] == 1)
        assert 3 <= small <= len(les["train_cases"]) // 3
        assert 6 <= sum(1 for c in les["test_cases"] if c["group"] == 1) <= 10
        if les["kind"] in ("fair", "group"):
            tree = lessonkit.fit(les, set(les["start"]))
            (big_r, big_t), (small_r, small_t) = lessonkit.group_scores(les, tree)
            assert big_r / big_t >= 0.85 and small_r / small_t <= 0.65       # right on average for the big group, wrong for the small one
            best = lessonkit.fit(les, set(les["best"]))
            assert lessonkit.group_scores(les, best)[1][0] >= 6


def test_the_distraction_lessons_are_fixed_by_switching_things_off():
    for les in lessons.SHELVES[2]["lessons"]:
        assert set(les["best"]) < set(les["fids"])
        assert SCORES[les["id"]][tuple(les["best"])] >= les["need"] > SCORES[les["id"]][tuple(les["fids"])]


@pytest.mark.parametrize("lid", ALL_IDS)
def test_the_golden_tree_for_the_best_set(lid):
    les = lessons.BY_ID[lid]
    tree = lessonkit.fit(les, set(les["best"]), drop_flagged=True)
    assert [line["text"] for line in learner.tree_lines(tree, les["by_id"], les["bins"])] == les["golden"]
    assert learner.tree_depth(tree) <= 3
    assert learner.used_features(tree) <= set(les["best"])


def test_no_set_of_switches_ever_grows_a_deeper_tree_or_uses_a_switched_off_feature():
    for les in lessons.ALL:
        for on in SCORES[les["id"]]:
            tree = lessonkit.fit(les, set(on))
            assert learner.tree_depth(tree) <= learner.MAX_DEPTH and learner.used_features(tree) <= set(on)


def test_the_frozen_files_are_exactly_what_the_builder_writes():
    for name, text in build_lessons.build_all().items():
        assert (GAME_DIR / name).read_text(encoding="utf-8") == text, name


def test_the_builder_refuses_a_lesson_it_cannot_prove():
    spec = dict(lesson_specs.SPECS[0], rule=lambda v: 0, id="impossible")           # one bin only: never balanced
    with pytest.raises(SystemExit):
        old = build_lessons.MAX_SEEDS
        build_lessons.MAX_SEEDS = 30
        try:
            build_lessons.build_one(spec, 0, 1)
        finally:
            build_lessons.MAX_SEEDS = old


def test_every_spec_has_its_lesson_and_the_same_order():
    assert [s["id"] for s in lesson_specs.SPECS] == ALL_IDS
    for s, les in zip(lesson_specs.SPECS, lessons.ALL):
        assert s["title"] == les["title"] and s["needs"] == les["needs"] and s["shelf"] == les["shelf"]


def test_the_engine_has_no_random_source_or_clock():
    for path in GAME_DIR.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+(random|time|datetime|secrets|uuid)\b", text, flags=re.M), path.name
        assert "os.urandom" not in text and "perf_counter" not in text, path.name


def test_the_lesson_texts_stay_short():
    for les in lessons.ALL:
        assert len(les["task"]) <= 150, les["id"]
        for f in les["features"]:
            assert len(f["about"]) <= 60, (les["id"], f["id"])
