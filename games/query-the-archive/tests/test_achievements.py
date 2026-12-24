"""Milestone 6: fourteen achievements, a matching manifest, and every one reachable by playing, in any order, with no luck."""

import json
from pathlib import Path

import achievements
import game
import slips
from helpers import call, file, new_game

GAME_DIR = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]


def earned():
    return game.get_state().get("achievements_earned", [])


def test_the_manifest_matches_the_engine():
    assert len(MANIFEST) == 14 == achievements.TOTAL_ACHIEVEMENTS
    for entry, (i, label, description, _fact, need) in zip(MANIFEST, achievements.ACHIEVEMENTS):
        assert entry == {"id": i, "label": label, "description": description} and need >= 1


def test_every_achievement_is_reachable_by_playing():
    new_game()
    assert earned() == [] and call("open")["achievements_summary"]["earned"] == 0
    file("c1s1")
    assert "first_slip" in earned()
    for slip_id in slips.IDS[:10]:
        file(slip_id)
    assert {"ten_slips", "shelf_done", "clean_search", "exact_words", "tidy_query"} <= set(earned())
    call("slip", id="c5s1")
    call("hint"), call("hint"), call("hint")
    assert "second_opinion" in earned()
    call("search", text="DROP TABLE logs")
    assert "refused" in earned()
    for slip_id in slips.IDS:
        file(slip_id)
    assert sorted(earned()) == sorted(achievements.IDS)
    view = call("open")
    assert view["achievements_summary"]["earned"] == 14 and view["goals"] == []


def test_clean_and_exact_are_never_lost_for_good():
    """A player who got every first try wrong and opened every hint can still earn them on fresh pages."""
    new_game()
    for slip_id in slips.IDS[:10]:
        call("slip", id=slip_id)
        call("hint"), call("hint"), call("hint")
        call("search", text="SELECT 1")
        call("search", text=slips.BY_ID[slip_id]["ref"])
    assert not {"clean_search", "exact_words", "tidy_query"} & set(earned())
    for slip_id in slips.IDS[:10]:
        call("slip", id=slip_id)
        assert call("fresh")["ok"]
        call("search", text=slips.BY_ID[slip_id]["ref"])
    assert {"clean_search", "exact_words", "tidy_query"} <= set(earned())


def test_every_achievement_shows_a_number():
    new_game()
    for a in call("open")["achievements"]:
        assert 0 <= a["have"] <= a["need"] and a["description"]
