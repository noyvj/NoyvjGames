"""Fourteen achievements: the manifest matches the engine, and every one can be reached in one workshop."""

import json
from pathlib import Path

import achievements
import briefs
import game

GAME_DIR = Path(__file__).resolve().parent.parent


def send(action, **more):
    return json.loads(game.handle(json.dumps(dict(more, action=action))))


def test_the_manifest_the_hub_reads_matches_the_engine():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))
    assert manifest == achievements.manifest()
    ids = [a["id"] for a in manifest["achievements"]]
    assert len(ids) == len(set(ids)) == 14


def test_every_achievement_can_be_earned_and_a_saved_list_is_never_trusted():
    game.game.__init__()
    assert achievements.earned(game.game) == []
    for brief in briefs.ALL:
        send("brief", id=brief["id"])
        send("filter", family="")
        send("filter", clear=True)
        send("clearfilter")
        for pid, mid in brief["answer"].items():
            send("put", part=pid, material=mid)
        send("check")
        for i in range(len(briefs.views_of(brief))):
            send("note", index=i)
    for _ in range(3):
        send("hint")
    assert set(achievements.earned(game.game)) == {a[0] for a in achievements.ACHIEVEMENTS}
    saved = game.get_state()
    assert set(saved["achievements_earned"]) == set(achievements.earned(game.game))
    game.load_state({"achievements_earned": saved["achievements_earned"]})
    assert achievements.earned(game.game) == []
    game.load_state(saved)
    assert set(achievements.earned(game.game)) == {a[0] for a in achievements.ACHIEVEMENTS}
    game.game.__init__()


def test_nothing_earned_is_ever_lost_by_playing_on():
    game.game.__init__()
    send("put", material="steel")
    send("check")
    before = set(achievements.earned(game.game))
    send("put", material="cork")
    send("check")
    send("take", part="head")
    assert before and before <= set(achievements.earned(game.game))
    game.game.__init__()
