"""All 14 are reachable, computed from facts and listed in the manifest the hub reads."""

import json
from pathlib import Path

import achievements
import cases
import game
from helpers import close, close_all, fresh, h

MANIFEST = json.loads((Path(__file__).resolve().parent.parent / "achievements.json").read_text(encoding="utf-8"))["achievements"]


def test_the_manifest_matches_the_engine():
    assert [(a["id"], a["label"], a["description"]) for a in MANIFEST] == [(a[0], a[1], a[2]) for a in achievements.ACHIEVEMENTS]
    assert len(MANIFEST) == 14


def test_every_achievement_can_be_earned():
    fresh()
    h("check", on=False)
    for case_id in cases.ORDER[:5]:
        close(case_id)
    h("check", on=True)
    close_all_left = [i for i in cases.ORDER[5:]]
    for case_id in close_all_left:
        data = cases.BY_ID[case_id]
        h("case", id=case_id)
        if data.get("joker") is not None:
            h("mark_crew", p=data["joker"], value="L")
        assert h("name", who=data["answer"])["case"]["solved"] == 3
    h("case", id="c1n1")
    for _ in range(3):
        h("hint")
    for _ in range(5):
        out = h("practice")
        out = h("name", who=game.case_of(out["case"]["id"])[0]["answer"])
    earned = {a["id"] for a in out["achievements"] if a["earned"]}
    assert earned == set(achievements.IDS), sorted(set(achievements.IDS) - earned)
    assert game.get_state()["achievements_earned"] == list(achievements.IDS)
    assert out["totals"]["files"] == 24 and out["goals"] == []


def test_a_fresh_game_has_three_goals_and_nothing_earned():
    out = fresh()
    assert len(out["goals"]) == 3 and out["achievements_summary"]["earned"] == 0
    assert close_all()["achievements_summary"]["earned"] >= 9
