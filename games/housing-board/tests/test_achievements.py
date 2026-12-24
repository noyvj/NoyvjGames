"""All fourteen are reachable by playing, the manifest matches the code, and none is earned by a fresh game."""

import json
from pathlib import Path

import achievements
import game
import people
from helpers import apply, call, fresh, plan_housing, play, play_everything
from voices import VOICE_IDS

MANIFEST = json.loads((Path(__file__).resolve().parent.parent / "achievements.json").read_text(encoding="utf-8"))


def earned():
    return {a["id"] for a in call(action="open")["achievements"] if a["earned"]}


def test_the_manifest_matches_the_code():
    assert [a["id"] for a in MANIFEST["achievements"]] == list(achievements.IDS)
    assert len(achievements.IDS) == len(set(achievements.IDS)) == 14
    for listed, row in zip(MANIFEST["achievements"], achievements.ACHIEVEMENTS):
        assert (listed["label"], listed["description"]) == (row[1], row[2])


def test_a_fresh_game_has_none_and_every_one_can_be_earned():
    fresh()
    assert earned() == set()
    for v in VOICE_IDS:
        call(action="hear", voice=v)
    assert earned() == {"fair_hearing"}
    play_everything()
    met = {w for plans in game.game.s.records.values() for p in plans for w in p.values()}
    for household in people.IDS:
        if household not in met:
            rid, plan = plan_housing(household)
            call(action="round", id=rid)
            apply(plan)
    assert earned() == set(achievements.IDS), set(achievements.IDS) - earned()
    assert game.get_state()["achievements_earned"] == list(achievements.IDS)


def test_a_first_home_is_earned_by_any_placement_and_survives_a_reload():
    fresh()
    play("r01", {})
    assert earned() == set()
    view = call(action="open")
    call(action="place", household=view["round"]["households"][0]["id"], home=view["round"]["homes"][0]["id"])
    assert "first_home" in earned()
    data = game.get_state()
    fresh()
    game.load_state(data)
    assert "first_home" in earned()
