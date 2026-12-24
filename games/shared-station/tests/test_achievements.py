"""The manifest matches the engine, each achievement sits at exactly its threshold, and none needs a friend or luck.
(Reaching all fourteen through the real requests is in test_game.py.)"""

import json
from pathlib import Path

import achievements
import deeds
import progress

MANIFEST = json.loads((Path(__file__).resolve().parent.parent / "achievements.json").read_text(encoding="utf-8"))


def test_the_manifest_is_the_fourteen_from_the_engine():
    assert [(a["id"], a["label"], a["description"]) for a in MANIFEST["achievements"]] == [a[:3] for a in achievements.ACHIEVEMENTS]
    assert len(set(achievements.IDS)) == 14


def test_each_is_earned_at_its_threshold_and_not_before():
    for achievement_id, _label, _text, fact, need in achievements.ACHIEVEMENTS:
        assert achievement_id not in achievements.earned({fact: need - 1})
        assert achievement_id in achievements.earned({fact: need})
    fresh = achievements.facts(progress.Progress())
    assert achievements.earned(fresh) == [] and achievements.summary(fresh) == "0 of 14 achievements earned"


def test_facts_come_from_what_is_remembered():
    state = progress.Progress()
    state.lit = set(deeds.ORDER[:10])
    values = achievements.facts(state)
    assert values["lit"] == 10 and values["rings"] == 1 and values["games"] >= 9
    assert {"ten_lights", "ring_lit", "first_light"} <= set(achievements.earned(values))
    state.lit = set(deeds.ORDER)
    assert achievements.facts(state)["games"] == len(deeds.DEED_GAMES)
