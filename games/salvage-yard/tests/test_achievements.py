"""Achievements: the manifest matches the rules and every one can be earned."""

import json
from pathlib import Path

import achievements
import game
from helpers import fresh, h, play, play_all

GAME_DIR = Path(__file__).resolve().parent.parent


def test_the_manifest_matches_the_rules():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert manifest == [{"id": i, "label": label, "description": d} for i, label, d, _f, _n in achievements.ACHIEVEMENTS]
    assert len(set(achievements.IDS)) == achievements.TOTAL == 14


def test_a_fresh_game_has_none_and_three_goals():
    fresh()
    view = h("open")
    assert view["achievements_summary"]["earned"] == 0 and len(view["goals"]) == 3


def test_all_fourteen_can_be_earned():
    fresh()
    play_all()
    earned = set(game.get_state()["achievements_earned"])
    assert set(achievements.IDS) - earned <= {"odd_one", "parts_drawer"}
    play("odd-3")
    assert set(game.get_state()["achievements_earned"]) == set(achievements.IDS)


def test_slips_and_hints_still_fill_the_shelf():
    fresh()
    play_all(slip=True, hint=True)
    earned = game.get_state()["achievements_earned"]
    assert "full_shelf" in earned and "every_voice" in earned and "parts_drawer" in earned
    assert "clean_bench" not in earned and "own_two_hands" not in earned
