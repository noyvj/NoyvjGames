import json

from helpers import GAME_DIR, fresh, play_plan, send

import achievements
import game
from content import CONTENT
from engine import Fight
from progress import Progress

MANIFEST = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]


def test_manifest_matches_the_checks():
    ids = [a["id"] for a in MANIFEST]
    assert len(ids) == len(set(ids)) == 15
    assert sorted(ids) == sorted(achievements.facts(Progress()))
    assert all(a["label"] and a["description"] for a in MANIFEST)


def test_nothing_is_earned_at_the_start():
    view = fresh()
    assert [a for a in view["achievements"] if a["earned"]] == []
    assert view["collection"]["percent"] == 0
    assert game.get_state()["achievements_earned"] == []


def test_play_earns_them_and_the_save_lists_them():
    fresh()
    play_plan("s01", "cool")
    send("chart")
    play_plan("s01", "quick")
    view = send("chart")
    earned = [a["id"] for a in view["achievements"] if a["earned"]]
    assert "first_clear" in earned
    assert game.get_state()["achievements_earned"] == earned
    assert view["collection"]["percent"] > 0
    assert any(m["fired"] for m in view["collection"]["modules"]) and view["collection"]["enemies"][0]["beaten"]


def test_earned_is_computed_not_read():
    fresh()
    game.load_state({"achievements_earned": ["full_chart"], "progress": {}})
    assert not [a for a in send("open")["achievements"] if a["earned"]]


def test_full_progress_earns_everything():
    progress = Progress()
    for sector in CONTENT.sector_rows:
        progress.medals[sector["id"]] = ["clear", "quick", "cool"]
    progress.nodes = [n["id"] for n in CONTENT.tree["nodes"]]
    progress.fired = list(CONTENT.modules)
    progress.beaten = list(CONTENT.enemies)
    progress.feats = ["survived_meltdown", "full_rotation", "no_overclock"]
    progress.ships_cleared = list(CONTENT.ships)
    progress.stats["best_hit"] = 30
    assert len(achievements.earned(progress)) == 15
    assert achievements.collection(progress)["percent"] == 100


def test_the_big_bang_is_reachable_with_unlocks():
    fight = Fight(["lance", "shield", "shield", "shield", "shield", "amplifier"], "warden")
    fight.heat = 8
    fight.fire(True)
    assert fight.best_hit >= achievements.NEED_BIG_HIT
