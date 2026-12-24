"""All 14 achievements: the manifest matches the engine, every one is reached by playing the planned weeks, and the save lists what is earned."""

import json
from pathlib import Path

import achievements
import game
import weeks
from helpers import call, fresh, play

GAME_DIR = Path(__file__).resolve().parent.parent


def earned():
    return {a["id"] for a in call(action="open")["achievements"] if a["earned"]}


def test_the_manifest_matches_the_engine():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(a["id"], a["label"], a["description"]) for a in manifest] == [(a[0], a[1], a[2]) for a in achievements.ACHIEVEMENTS]
    assert len(manifest) == 14 and len({a["id"] for a in manifest}) == 14


def test_every_achievement_can_be_reached_by_playing():
    fresh()
    assert earned() == set()
    for wid in weeks.ORDER:
        play(wid)
    assert earned() == set(achievements.IDS)
    saved = game.get_state()
    assert set(saved["achievements_earned"]) == set(achievements.IDS)
    call(action="reset")
    game.load_state(json.loads(json.dumps(saved)))
    assert earned() == set(achievements.IDS)


def test_an_unsafe_try_only_delays_allergy_safe_and_a_restart_clears_it():
    fresh()
    call(action="add", family="okafor", item="rice")
    game.game.s.tried.add("w01")
    play_view = call(action="use")
    assert not play_view["ok"]
    call(action="restart")
    play("w01")
    assert next(a for a in call(action="open")["achievements"] if a["id"] == "allergy_safe")["have"] == 1


def test_the_goals_strip_shows_three_and_the_earned_list_is_never_believed():
    game.load_state({"achievements_earned": list(achievements.IDS)})
    assert earned() == set()
    assert len(call(action="open")["goals"]) == 3
