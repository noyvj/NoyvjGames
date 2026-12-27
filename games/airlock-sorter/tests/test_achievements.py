"""Achievements: the manifest matches the rules, every one can be earned, and only the clock one needs a clock."""

import json
from pathlib import Path

import achievements
import game
import shifts
from helpers import fresh, h, play, play_all, send

GAME_DIR = Path(__file__).resolve().parent.parent


def test_the_manifest_matches_the_rules():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert manifest == [{"id": i, "label": label, "description": d} for i, label, d, _f, _n in achievements.ACHIEVEMENTS]
    assert len(set(achievements.IDS)) == achievements.TOTAL == 14


def test_a_fresh_game_has_none_and_three_goals():
    fresh()
    view = h("open")
    assert view["achievements_summary"]["earned"] == 0 and len(view["goals"]) == 3


def test_practice_alone_earns_all_but_the_clock_one():
    fresh("practice")
    play_all()
    play_all()
    h("start", shift="e1")
    send(False)
    send(True)
    earned = set(game.get_state()["achievements_earned"])
    assert set(achievements.IDS) - earned == {"on_the_clock"}


def test_the_slower_clock_earns_the_last_one():
    fresh("practice")
    play_all()
    play_all()
    h("start", shift="e1")
    send(False)
    send(True)
    h("speed", level="slower")
    play("e1")
    assert set(game.get_state()["achievements_earned"]) == set(achievements.IDS)


def test_finishing_every_shift_once_with_misses_still_earns_the_patches():
    fresh("practice")
    for shift in shifts.SHIFTS:
        play(shift["id"], misses=tuple(range(12)))
    earned = game.get_state()["achievements_earned"]
    assert "full_sleeve" in earned and "clean_shift" not in earned
    assert h("open")["stats"]["patches"] == 12
