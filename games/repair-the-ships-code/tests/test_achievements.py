"""The fourteen achievements: the manifest matches the code, each is reachable by playing, none can be lost and each shows a number."""

import json
from pathlib import Path

import pytest

import achievements
import game
import levels
import state as states
from levelkit import apply_edits

GAME_DIR = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]


def h(action, **extra):
    return json.loads(game.handle(json.dumps(dict(extra, action=action))))


@pytest.fixture(autouse=True)
def fresh():
    h("restart")


def fix(lid):
    h("level", id=lid)
    h("run", code=levels.BY_ID[lid]["fix"])


def earned():
    return game.get_state().get("achievements_earned", [])


def test_the_manifest_is_the_list_the_engine_uses():
    assert [(a["id"], a["label"], a["description"]) for a in MANIFEST] == [(i, l, d) for i, l, d, _f, _n in achievements.ACHIEVEMENTS]
    assert len(MANIFEST) == 14 and len(set(achievements.IDS)) == 14


def test_every_achievement_shows_a_number_and_a_fresh_game_has_none():
    v = h("open")
    assert v["achievements_summary"]["earned"] == 0
    assert all(a["need"] >= 1 and 0 <= a["have"] <= a["need"] for a in v["achievements"])


def test_hints_and_retries_never_lock_anything_out_because_reset_gives_a_fresh_try():
    for lid in ("r1", "r2", "r3", "r4", "r5", "r6"):
        h("level", id=lid)
        h("run")                                  # a first run that fails
        for _ in range(3):
            h("hint")
        fix(lid)
    assert "loop_tamer" in earned() and "no_peeking" not in earned() and "all_ticks" not in earned()
    for lid in ("r1", "r2", "r3", "r4", "r5", "r6"):
        h("level", id=lid)
        h("reset")
        fix(lid)
    assert "no_peeking" in earned() and "all_ticks" in earned()


def test_a_chapter_is_needed_for_chapter_online():
    for lid in ("n1", "n2", "n3", "n4", "n5"):
        fix(lid)
    assert "chapter_online" not in earned() and "bug_hunter" in earned()
    fix("n6")
    assert "chapter_online" in earned()


def test_the_fix_must_be_small_to_be_tidy_and_can_be_redone():
    lv = levels.BY_ID["n2"]
    h("level", id="n2")
    h("run", code="def oxygen_hours(days):\n    return days * 24")
    assert "first_green" in earned() and "tidy_fix" not in earned()
    h("reset")
    h("run", code=apply_edits(lv["code"], lv["edits"]))
    assert "tidy_fix" in earned()


def test_nothing_is_ever_taken_away():
    fix("n1")
    before = earned()
    h("run", code="def fuel_left(full, used):\n    return 0")
    h("reset")
    h("run")
    assert set(before) <= set(earned())


def test_facts_come_only_from_the_progress():
    base = states.fresh()
    base["fixed"] = list(levels.ORDER)
    assert achievements.facts(base)["fixed"] == 36 and achievements.facts(base)["kinds"] == 12
