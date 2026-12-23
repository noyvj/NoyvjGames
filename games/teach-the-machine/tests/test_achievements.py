"""Milestone 6: the 14 achievements (manifest, pure checks over the saved state, panel and toast wiring, and a real play-through that earns every one)."""

import json
import re
from pathlib import Path

import pytest

import achievements
import game as game_module
import learner
import lessonkit
import lessons
import subsets
import why

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
APP = (GAME_DIR / "app.js").read_text(encoding="utf-8")
BY_ID = {a[0]: a for a in achievements.ACHIEVEMENTS}


@pytest.fixture(autouse=True)
def fresh():
    game_module.handle(json.dumps({"action": "reset"}))
    yield
    game_module.handle(json.dumps({"action": "reset"}))


def do(**request):
    return json.loads(game_module.handle(json.dumps(request)))


def earned_ids():
    return {a["id"] for a in do(action="open")["achievements"] if a["earned"]}


def set_switches(wanted):
    for f in do(action="open")["lesson"]["features"]:
        if f["on"] != (f["id"] in wanted):
            do(action="toggle", feature=f["id"])


def clear(lid):
    les = lessons.BY_ID[lid]
    do(action="pick", lesson=lid)
    set_switches(set(les["best"]))
    for i in les["mislabelled"]:
        do(action="aside", case=les["train_cases"][i]["id"])
    do(action="train")
    return do(action="test")


# ---- the manifest ------------------------------------------------------------------------------------------------------------------
def test_manifest_matches_the_engine_table_and_has_fourteen():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [m["id"] for m in manifest] == list(achievements.IDS) and len(manifest) == 14 == len(set(achievements.IDS))
    for entry, row in zip(manifest, achievements.ACHIEVEMENTS):
        assert entry == {"id": row[0], "label": row[1], "description": row[2]}


def test_the_plans_fourteen_names_are_all_there():
    assert {a[1] for a in achievements.ACHIEVEMENTS} == {
        "First Lesson", "Ten Cleared", "Twenty-Five Cleared", "All Forty", "Shelf Done", "Three Shelves", "Why Opened", "Why Collected", "The Right Few",
        "Less Is More", "Shortcut Spotted", "Fair Treatment", "Tutor's Patience", "Full Notebook"}


def test_every_achievement_has_a_visible_number_and_none_is_hidden_or_timed():
    for a in do(action="open")["achievements"]:
        assert a["need"] >= 1 and a["have"] == 0 and not a["earned"]
        assert a["label"].strip() and a["description"].endswith(".")
    assert "hidden" not in (GAME_DIR / "achievements.json").read_text(encoding="utf-8").lower()
    for _i, label, description, fact, _n in achievements.ACHIEVEMENTS:
        for word in ("day", "week", "streak", "daily", "minute", "second", "random", "luck", "fast", "speed"):
            assert word not in description.lower().replace(".", "").split(), (label, word)
        assert fact in achievements.FACTS


def test_the_numbers_follow_the_size_of_the_game():
    assert BY_ID["all_forty"][4] == lessons.TOTAL == 40 and BY_ID["fair_treatment"][4] == 8 == len(lessons.SHELVES[4]["lessons"])
    assert BY_ID["first_lesson"][4] < BY_ID["ten_cleared"][4] < BY_ID["twenty_five_cleared"][4] < BY_ID["all_forty"][4]
    assert BY_ID["why_collected"][4] == len(why.CATEGORY_IDS) == 5 and BY_ID["tutors_patience"][4] == 50 and BY_ID["the_right_few"][4] == 10
    assert BY_ID["full_notebook"][4] == 45                              # five kinds of mistake plus one card per lesson


def test_the_achievement_text_never_gives_away_a_lesson_or_a_feature():
    text = json.dumps(do(action="open")["achievements"])
    for les in lessons.ALL:
        assert les["title"] not in text and les["learned"] not in text


# ---- the pure checks ---------------------------------------------------------------------------------------------------------------
def test_each_achievement_needs_what_it_says_and_not_less():
    zero = achievements.facts_of({}, {}, {})
    assert achievements.earned(zero) == []
    for aid, fact, need in ((a[0], a[3], a[4]) for a in achievements.ACHIEVEMENTS):
        assert aid not in achievements.earned(dict(zero, **{fact: need - 1})) and aid in achievements.earned(dict(zero, **{fact: need})), aid


def test_facts_count_shelves_best_marks_and_fewer_features_from_the_cleared_lessons():
    first = lessons.SHELVES[0]["lessons"]
    cleared = {first[0]["id"]: first[0]["best"], first[1]["id"]: ["heat", "handle", "number"]}
    facts = achievements.facts_of(cleared, {"trains": 7, "whys": 2}, {"shortcut": ["east-dock"], "missing": ["ripe-crates"]})
    assert facts == {"cleared": 2, "shelves": 0, "whys": 2, "notebook": 2, "best": 1, "less": 1, "shortcut": 1, "fair": 0, "trains": 7, "book": 4}
    all_first = {les["id"]: les["best"] for les in first}
    assert achievements.facts_of(all_first, {}, {})["shelves"] == 1


def test_a_clear_with_every_switch_on_is_not_less_is_more():
    les = lessons.BY_ID["ripe-crates"]
    assert len(les["start"]) == 3 and achievements.facts_of({les["id"]: ["glow", "stripes", "weight"]}, {}, {})["less"] == 0
    assert achievements.facts_of({les["id"]: ["glow"]}, {}, {})["less"] == 1


# ---- in the save -------------------------------------------------------------------------------------------------------------------
def test_the_save_lists_what_is_earned_and_never_reads_it_back():
    clear("ripe-crates")
    state = json.loads(json.dumps(game_module.get_state()))
    assert state["achievements_earned"] == ["first_lesson", "less_is_more"]
    game_module.handle(json.dumps({"action": "reset"}))
    assert "achievements_earned" not in game_module.get_state()
    forged = {"schema": 1, "achievements_earned": list(achievements.IDS)}
    game_module.load_state(forged)
    assert earned_ids() == set() and "achievements_earned" not in game_module.get_state()
    game_module.load_state(state)
    assert earned_ids() == {"first_lesson", "less_is_more"}


# ---- the page ----------------------------------------------------------------------------------------------------------------------
def test_the_panel_the_toggle_the_toast_and_the_share_script_are_wired():
    ids = set(re.findall(r'(?<![-\w])id="([^"]+)"', HTML))
    assert {"achievements-panel", "achievements-toggle-button", "achievements-list", "achievements-count"} <= ids
    assert 'data-game-id="teach-the-machine"' in re.search(r'<script src="../../shared/achievement-share.js"[^>]*>', HTML).group(0)
    assert '"achievements-panel"' in APP and "Achievement unlocked: " in APP and "knownEarned = null" in APP and '"achievements.py"' in APP
    assert "achievements-toggle-button" in HTML[HTML.index("KeyboardShortcuts.init("):]
    assert '"achievements", "changelog"' in APP                          # Escape closes it


# ---- reachability: every achievement can be earned by playing --------------------------------------------------------------------
def find_why(category):
    """(lesson, switches, case id) where a real play finds a wrong answer of this kind: tried over every lesson and every set of switches."""
    for les in lessons.ALL:
        drop = set()
        for on in subsets.all_scores(les):
            if not on:
                continue
            tree = lessonkit.fit(les, set(on))
            for c in les["test_cases"]:
                if learner.predict(tree, c) != c["label"] and why.categorise(les, set(on), c, drop) == category:
                    return les, set(on), c["id"]
    raise AssertionError(category)


def test_every_achievement_can_be_earned_by_playing_and_not_before():
    do(action="open")
    assert earned_ids() == set()
    # clear shelf by shelf with the best features (the wrong examples of a log set aside), watching the early ones arrive on time
    for s in range(5):
        for les in lessons.SHELVES[s]["lessons"]:
            clear(les["id"])
            n = len(do(action="open")["gallery"])
            ids = earned_ids()
            assert ("first_lesson" in ids) == (n >= 1) and ("ten_cleared" in ids) == (n >= 10) and ("all_forty" in ids) == (n >= 40)
    ids = earned_ids()
    assert {"first_lesson", "ten_cleared", "twenty_five_cleared", "all_forty", "shelf_done", "three_shelves", "the_right_few", "less_is_more", "fair_treatment"} <= ids
    assert "why_opened" not in ids and "tutors_patience" not in ids and "full_notebook" not in ids
    # a Why on each of the five kinds of mistake, by real presses
    for category in why.CATEGORY_IDS:
        les, on, case = find_why(category)
        do(action="pick", lesson=les["id"])
        do(action="reset_switches")                           # puts every example back, so a log's wrong answers are in play again
        set_switches(on)
        do(action="train")
        do(action="test")
        v = do(action="why", case=case)
        assert v["lesson"]["why"]["category"] == category
    ids = earned_ids()
    assert {"why_opened", "why_collected", "shortcut_spotted"} <= ids and "full_notebook" in ids and "tutors_patience" not in ids
    for _ in range(50):
        do(action="train")
    assert earned_ids() == set(achievements.IDS)
    assert game_module.get_state()["achievements_earned"] == list(achievements.IDS)
