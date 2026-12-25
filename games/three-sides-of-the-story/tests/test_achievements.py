"""The 14 achievements: the manifest matches, and playing really earns every one of them."""

import json
from pathlib import Path

import achievements
import events
import game
from cards import CARDS
from helpers import call, fresh, play
from story import STORIES, THREADS, VIEWS

GAME_DIR = Path(__file__).resolve().parent.parent


def test_the_manifest_matches_the_code():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(m["id"], m["label"], m["description"]) for m in manifest] == [a[:3] for a in achievements.ACHIEVEMENTS]
    assert len(manifest) == 14 and len(set(achievements.IDS)) == 14


def test_every_achievement_can_really_be_earned():
    fresh()
    for thread in THREADS:
        for ending in STORIES[thread]["endings"]:
            play(thread, ending)
    for event_id in events.ORDER:
        assert call("compare", event=event_id)["ok"], event_id
    for card_id in CARDS:
        call("card", id=card_id)
    for _ in range(5):
        call("thread", id=VIEWS[0])
        call("rewind", to=0)
        call("pick", i=0)
    for _ in range(3):
        view = call("hint")
    assert view["achievements_summary"]["earned"] == 14, [a["id"] for a in view["achievements"] if not a["earned"]]
    assert sorted(game.get_state()["achievements_earned"]) == sorted(achievements.IDS)
    totals = view["totals"]
    assert totals["percent"] == 100 and totals["versions"] == 30 and totals["notes"] == 24 and totals["scenes"] == 50
    assert view["goals"] == [] and view["cards"]["read"] == 36 == len(view["cards"]["list"])


def test_the_goals_are_the_three_nearest():
    fresh()
    view = call("open")
    assert len(view["goals"]) == 3 and view["achievements_summary"]["earned"] == 0
