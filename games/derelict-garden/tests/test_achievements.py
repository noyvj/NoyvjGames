"""All 14 achievements: the manifest matches the engine, each can be reached by playing, and the save lists what is earned."""

import json
from pathlib import Path

import achievements
import game
import sections
from helpers import free_square, fresh, h, place_all, restore_all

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
    restore_all()
    assert earned() == set(achievements.IDS) - {"moved_things", "moss_approves"}
    h("section", id="s1")
    cell = next(iter(sections.BY_ID["s1"]["answer"]))
    item = sections.BY_ID["s1"]["answer"][cell]
    free = free_square("s1")
    h("move", **{"from": cell, "to": free})
    h("move", **{"from": free, "to": cell})
    assert "moved_things" in earned()
    h("take", cell=cell)
    while game.game.state.placements < 1000:
        h("place", item=item, cell=free)
        h("take", cell=free)
    assert earned() == set(achievements.IDS)
    saved = game.get_state()
    assert set(saved["achievements_earned"]) == set(achievements.IDS)
    h("reset")
    game.load_state(json.loads(json.dumps(saved)))
    assert earned() == set(achievements.IDS)


def test_the_earned_list_in_a_save_is_never_believed():
    game.load_state({"achievements_earned": list(achievements.IDS)})
    assert earned() == set()


def test_progress_counts_up_with_play():
    fresh()
    have = {a["id"]: a["have"] for a in place_all("s1")["achievements"]}
    assert have["first_sprout"] == 1 and have["ten_sprouts"] == 4 and have["full_bloom"] == 4 and have["moss_approves"] == 4
    assert have["tidy_beds"] == 1 and have["first_section"] == 1 and have["whole_book"] == 4
