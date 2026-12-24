"""The 14 achievements: the manifest matches the code, each can be reached through ordinary play, and none can be lost."""

import json
from pathlib import Path

import achievements
import game
import matcher
import tapes
import toolbox
from helpers import clear, clear_all, fresh, h

MANIFEST = json.loads((Path(__file__).resolve().parent.parent / "achievements.json").read_text(encoding="utf-8"))["achievements"]


def earned(view):
    return [a["id"] for a in view["achievements"] if a["earned"]]


def test_the_manifest_matches_the_code():
    assert [(a["id"], a["label"], a["description"]) for a in MANIFEST] == [(i, label, d) for i, label, d, _f, _n in achievements.ACHIEVEMENTS]
    assert len(MANIFEST) == 14 and len(set(achievements.IDS)) == 14


def test_the_answers_alone_hold_every_tool():
    found = set()
    for tape in tapes.ALL:
        found |= matcher.compile(tape["ref"]).tools
    assert found >= set(toolbox.IDS)


def test_every_achievement_is_reachable():
    assert earned(fresh()) == []
    view = clear("c1t1")
    assert "first_catch" in earned(view)
    clear_all()
    for tape_id in tapes.ORDER:                  # the readable answers too, which hold every tool
        h("tape", id=tape_id)
        h("type", pattern=tapes.BY_ID[tape_id]["ref"])
    for _ in range(3):
        h("hint")
    for _ in range(10):
        h("practice")
        h("type", pattern=game.game.tape["ref"])
    view = h("open")
    assert sorted(earned(view)) == sorted(achievements.IDS), [a for a in view["achievements"] if not a["earned"]]
    assert view["goals"] == [] and view["achievements_summary"]["earned"] == 14
    assert game.get_state()["achievements_earned"] == list(achievements.IDS)


def test_no_hints_can_still_be_earned_after_every_answer_was_opened():
    fresh()
    for tape in tapes.CHAPTERS[0]["tapes"]:
        h("tape", id=tape["id"])
        for _ in range(3):
            h("hint")
        h("use")
    assert "chapter_clear" in earned(h("open")) and "no_hints" not in earned(h("open"))
    for tape in tapes.CHAPTERS[0]["tapes"]:
        h("tape", id=tape["id"])
        h("again")
        h("type", pattern=tape["ref"])
    assert "no_hints" in earned(h("open"))


def test_a_nudge_does_not_spoil_no_hints():
    fresh()
    for tape in tapes.CHAPTERS[1]["tapes"]:
        h("tape", id=tape["id"])
        h("hint")
        h("type", pattern=tape["ref"])
    assert "no_hints" in earned(h("open"))


def test_goals_are_three_unearned_achievements_nearest_first():
    fresh()
    view = clear("c1t1")
    assert len(view["goals"]) == 3 and not set(g["id"] for g in view["goals"]) & set(earned(view))
