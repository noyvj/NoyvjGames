"""The 14 achievements: the manifest matches, and every one can really be earned by playing."""

import json
from pathlib import Path

import achievements
import valleys
from helpers import a_both_years_plan, apply, call, fresh, play, play_everything

GAME_DIR = Path(__file__).resolve().parent.parent


def earned():
    return [a["id"] for a in call(action="open")["achievements"] if a["earned"]]


def test_the_manifest_matches_the_engine():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(a["id"], a["label"], a["description"]) for a in manifest] == [a[:3] for a in achievements.ACHIEVEMENTS]
    assert len(manifest) == 14


def test_nothing_is_earned_at_the_start():
    fresh()
    assert earned() == []


def test_all_fourteen_can_be_earned():
    fresh()
    play_everything("fair")
    got = earned()
    assert "all_fair" in got and "whole_book" in got and "cheap_fair" in got
    valley_id, plan = a_both_years_plan()
    call(action="valley", id=valley_id)
    apply(plan)
    assert earned() == list(achievements.IDS)
    assert call(action="open")["achievements_summary"]["earned"] == 14


def test_an_achievement_once_earned_stays_when_the_map_is_taken_apart():
    fresh()
    play("v01")
    before = earned()
    call(action="restart")
    assert earned() == before and "settled" in before


def test_both_years_belongs_to_the_dry_years():
    fresh()
    for valley_id in valleys.ORDER[:29]:           # every valley of the first four chapters
        play(valley_id, "fair")
    got = earned()
    assert "both_years" not in got and "river_done" in got and "dry_done" not in got
