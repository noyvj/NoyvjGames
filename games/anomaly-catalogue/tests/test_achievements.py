"""Fourteen achievements, the manifest the hub reads, and every one of them reachable by playing."""

import json
from pathlib import Path

import achievements
import rooms
from helpers import file_all, file_room, fresh, h

GAME_DIR = Path(__file__).resolve().parent.parent


def test_the_manifest_matches_the_engine():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(a["id"], a["label"], a["description"]) for a in manifest] == [a[:3] for a in achievements.ACHIEVEMENTS]
    assert len(manifest) == 14 == len(set(achievements.IDS))


def test_all_fourteen_are_reachable_on_normal():
    fresh()
    file_all()
    for _ in range(10):
        out = h("lens", x=50, y=50)
    assert out["achievements_summary"]["earned"] == 14 and all(a["earned"] for a in out["achievements"]) and out["goals"] == []


def test_first_entry_and_the_floor_and_sharp_eyes_marks():
    fresh()
    out = file_room("r01", 1)
    assert [a["id"] for a in out["achievements"] if a["earned"]] == ["first_entry"]
    h("hint")
    for rid in rooms.on_floor(1)[1:]:
        h("room", id=rid)
        h("hint")
        file_room(rid)
    anomalies = rooms.anomalies("r01")[1:]
    h("room", id="r01")
    for anomaly in anomalies:
        r = anomaly["rects"][0]
        h("tap", x=r[0] + r[2] / 2, y=r[1] + r[3] / 2)
        out = h("file", kind=anomaly["kind"])
    earned = {a["id"] for a in out["achievements"] if a["earned"]}
    assert "lobby_done" in earned and "sharp_eyes" not in earned          # every Lobby room had a hint opened
    out = file_room("r05")
    assert "sharp_eyes" in {a["id"] for a in out["achievements"] if a["earned"]}


def test_goals_are_the_three_nearest():
    fresh()
    goals = h("open")["goals"]
    assert len(goals) == 3 and all(not g["earned"] for g in goals)
