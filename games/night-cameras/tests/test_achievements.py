"""The 14 achievements: the manifest matches the code, and playing can reach every one of them."""

import json
from pathlib import Path

import achievements
import cases
import game
from helpers import call, solve, start

GAME_DIR = Path(__file__).resolve().parent.parent


def earned():
    return {a["id"] for a in call({"action": "open"})["achievements"] if a["earned"]}


def test_the_manifest_is_the_code():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(a["id"], a["label"], a["description"]) for a in manifest] == [(a[0], a[1], a[2]) for a in achievements.ACHIEVEMENTS]
    assert len(manifest) == 14 and len(set(achievements.IDS)) == 14


def test_playing_earns_every_one_of_the_fourteen():
    start()
    assert earned() == set()
    solve("c1n1")
    assert earned() == {"first_case"}
    for _ in range(3):
        call({"action": "hint"})
    assert "second_opinion" in earned()
    for case_id in cases.ORDER[1:6]:
        solve(case_id)
    assert {"chapter_closed", "clean_eye", "right_camera"} <= earned()
    assert not {"blind_corner", "two_events", "quiet_building"} & earned()
    for case_id in cases.ORDER[6:]:
        solve(case_id)
    assert earned() == set(achievements.IDS)
    assert set(game.get_state()["achievements_earned"]) == set(achievements.IDS)


def test_a_rough_seal_can_be_bettered_for_spotless_log():
    start()
    call({"action": "case", "id": "c1n1"})
    call({"action": "answer", "picks": [{"cause": "bea", "k": 2}]})
    solve("c1n1")
    for case_id in cases.ORDER[1:]:
        solve(case_id)
    assert "spotless" not in earned() and "twenty_clean" in earned()
    call({"action": "case", "id": "c1n1"})
    call({"action": "fresh"})
    solve("c1n1")
    assert "spotless" in earned()


def test_goals_are_the_next_three_unearned():
    start()
    view = call({"action": "open"})
    assert len(view["goals"]) == 3 and not any(g["earned"] for g in view["goals"])
