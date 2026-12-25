"""The fourteen achievements: the manifest matches, each is reachable by playing, and they never come from the save's own list."""

import json
from pathlib import Path

import achievements
import evenings
import game
from helpers import deliver_all, fresh, h

GAME_DIR = Path(__file__).resolve().parent.parent


def test_the_manifest_matches_the_engine():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(a["id"], a["label"], a["description"]) for a in manifest] == [(a[0], a[1], a[2]) for a in achievements.ACHIEVEMENTS]
    assert len(manifest) == 14


def test_all_fourteen_are_reachable_by_playing():
    fresh()
    out = deliver_all()
    assert out["achievements_summary"]["earned"] == 11
    for n in (1, 2, 3):
        h("hour", n=n)
    for ending in ("last_message", "archived", "left_running"):
        out = h("ending", id=ending)
    assert out["achievements_summary"]["earned"] == 14
    assert sorted(game.get_state()["achievements_earned"]) == sorted(achievements.IDS)


def test_one_evening_earns_the_first_ones():
    fresh()
    h("evening", id="c1e1")
    for lines in evenings.BY_ID["c1e1"]["ref"]:
        for token in lines:
            h("say", token=token)
        out = h("send")
    earned = [a["id"] for a in out["achievements"] if a["earned"]]
    assert earned == ["first_evening", "delivered", "first_fragment"]


def test_goals_show_three_open_ones_with_counts():
    out = fresh()
    assert len(out["goals"]) == 3 and all(g["need"] >= 1 and g["have"] == 0 for g in out["goals"])
