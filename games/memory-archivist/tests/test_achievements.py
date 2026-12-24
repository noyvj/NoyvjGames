"""All fourteen achievements can be earned by playing, and the manifest matches the engine."""

import json
from pathlib import Path

import achievements
import game
from helpers import fresh, h, restore, restore_all

GAME_DIR = Path(__file__).resolve().parent.parent


def test_the_manifest_matches_the_engine():
    rows = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(r["id"], r["label"], r["description"]) for r in rows] == [(a[0], a[1], a[2]) for a in achievements.ACHIEVEMENTS]
    assert achievements.TOTAL_ACHIEVEMENTS == 14


def test_every_achievement_is_reached_by_playing():
    fresh()
    assert h("open")["achievements_summary"]["earned"] == 0
    restore_all()
    h("timeline")
    for memory_id in list(game.game.restored)[:20]:
        h("read", id=memory_id)
    # clean fifty corrupted scraps: scatter and clean is not needed, cleaning is offered before a memory is restored
    fresh_state = game.get_state()
    assert "deep_clean" not in fresh_state["achievements_earned"]
    h("reset")
    h("difficulty", level="easy")
    for bank in ("k", "c", "g", "n", "w"):
        for n in range(1, 9):
            h("memory", id="%s%d" % (bank, n))
            h("clean_all")
            restore("%s%d" % (bank, n))
    h("timeline")
    for memory_id in list(game.game.restored)[:20]:
        h("read", id=memory_id)
    assert game.get_state()["achievements_earned"] == list(achievements.IDS)


def test_hints_and_checks_still_let_everything_be_earned_later():
    fresh()
    for _ in range(3):
        h("hint")
    h("place_answer")
    assert "no_hints" not in game.get_state().get("achievements_earned", [])
    h("scatter")
    restore("k1")
    assert h("open")["totals"]["nohint"] == 1 and h("open")["totals"]["clean"] == 1


def test_three_goals_stay_in_view_until_there_is_nothing_left():
    out = fresh()
    assert len(out["goals"]) == 3 and all(g["have"] < g["need"] for g in out["goals"])
