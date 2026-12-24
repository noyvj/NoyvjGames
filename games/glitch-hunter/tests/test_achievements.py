"""All 14 achievements: the manifest matches the engine, each can be reached by playing, and the save lists what is earned."""

import json
from pathlib import Path

import achievements
import game
import rooms
from helpers import find_all, fresh, h, leave, walk

GAME_DIR = Path(__file__).resolve().parent.parent


def earned():
    return {a["id"] for a in h("open")["achievements"] if a["earned"]}


def test_the_manifest_matches_the_engine():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(a["id"], a["label"], a["description"]) for a in manifest] == [(a[0], a[1], a[2]) for a in achievements.ACHIEVEMENTS]
    assert len(manifest) == 14 and len({a["id"] for a in manifest}) == 14


def test_every_achievement_can_be_reached_by_playing():
    fresh()
    assert earned() == set()
    h("poke", on=True)
    walk("r04", rooms.BY_ID["r04"].data["glitches"][0]["route"])
    assert {"first_crack", "free_poke"} <= earned()
    h("poke", on=False)
    h("room", id="r01")
    for _ in range(3):
        h("hint")
    h("play")
    assert "second_opinion" in earned()
    for _ in range(10):
        walk("r01", rooms.BY_ID["r01"].data["glitches"][0]["route"])
        h("reset")
    assert "rewind_habit" in earned()
    for room in rooms.ALL:
        find_all(room.id)
        leave(room.id)
        if room.id in rooms.DECOYS:
            h("signoff")
    assert earned() == set(achievements.IDS)
    saved = json.loads(json.dumps(game.get_state()))
    assert set(saved["achievements_earned"]) == set(achievements.IDS)
    fresh()
    game.load_state(saved)
    assert earned() == set(achievements.IDS)


def test_the_earned_list_in_a_save_is_never_believed():
    fresh()
    game.load_state({"achievements_earned": list(achievements.IDS)})
    assert earned() == set()


def test_the_three_goals_are_the_nearest_unearned_ones():
    fresh()
    find_all("r10")
    goals = h("open")["goals"]
    assert len(goals) == 3 and not any(g["earned"] for g in goals)
    assert goals[0]["have"] / goals[0]["need"] >= goals[-1]["have"] / goals[-1]["need"]
