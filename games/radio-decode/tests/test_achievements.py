"""The fourteen achievements: the manifest matches the code, each is reachable by playing, none can be lost and each shows a number."""

import json
from pathlib import Path

import achievements
import game
import messages
from helpers import fresh, h, solve, solve_all

GAME_DIR = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]


def test_the_manifest_is_the_list_the_engine_uses():
    assert [(a["id"], a["label"], a["description"]) for a in MANIFEST] == [(i, l, d) for i, l, d, _f, _n in achievements.ACHIEVEMENTS]
    assert len(MANIFEST) == 14 and len(set(achievements.IDS)) == 14


def test_a_fresh_game_has_none_and_the_first_message_gives_the_first():
    v = fresh()
    assert v["achievements_summary"]["earned"] == 0 and "achievements_earned" not in game.get_state()
    v = solve("n01")
    assert [a["id"] for a in v["achievements"] if a["earned"]] == ["first_signal"]
    assert game.get_state()["achievements_earned"] == ["first_signal"]


def test_every_achievement_is_reachable_by_playing():
    fresh()
    h("jump", id="n01")
    for i in range(achievements.TURNS_NEEDED // 2):
        h("turn", by=5)
        h("turn", by=-5)
    v = solve_all()
    assert v["achievements_summary"]["earned"] == 14, [a["id"] for a in v["achievements"] if not a["earned"]]
    assert game.get_state()["achievements_earned"] == list(achievements.IDS)


def test_sharp_ear_counts_only_messages_with_no_wrong_file():
    ids = [m["id"] for m in messages.ALL][:12]
    facts = achievements.facts(ids, {ids[0]: 1, ids[1]: 4, ids[2]: 1}, 0)
    assert facts["sharp"] == 9 and "sharp_ear" not in achievements.earned(facts)
    assert "sharp_ear" in achievements.earned(achievements.facts(ids, {ids[0]: 1}, 0))


def test_key_keeper_needs_the_key_message_too_in_either_order():
    assert achievements.facts(["l01"], {}, 0)["keyed"] == 0
    assert achievements.facts(["l01", "n04"], {}, 0)["keyed"] == 1


def test_two_step_and_toolkit_full():
    assert "two_step" not in achievements.earned(achievements.facts(["n01"], {}, 0))
    assert "two_step" in achievements.earned(achievements.facts(["c03"], {}, 0))
    assert "toolkit_full" in achievements.earned(achievements.facts(["n01", "n03", "d01", "s01", "s04", "c01", "c02", "c03", "l01"], {}, 0))


def test_nothing_is_ever_taken_away_by_being_wrong_or_wandering():
    fresh()
    solve("n01")
    h("jump", id="n02")
    h("decoder", slot=1, name="bits")
    for i in range(30):
        h("read", i=0, letter="Z", all=True)
        h("file")
    assert game.get_state()["achievements_earned"] == ["first_signal"]
