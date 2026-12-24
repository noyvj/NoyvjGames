"""The 14 achievements: the manifest matches the code, each can be reached through ordinary play, and none can be lost."""

import json
from pathlib import Path

import achievements
import calc
import challenges
import game
import parts
from helpers import fresh, h, pass_all, pass_challenge, run

MANIFEST = json.loads((Path(__file__).resolve().parent.parent / "achievements.json").read_text(encoding="utf-8"))["achievements"]


def earned(view):
    return [a["id"] for a in view["achievements"] if a["earned"]]


def test_the_manifest_matches_the_code():
    assert [(a["id"], a["label"], a["description"]) for a in MANIFEST] == [(i, label, d) for i, label, d, _f, _n in achievements.ACHIEVEMENTS]
    assert len(MANIFEST) == 14 and len(set(achievements.IDS)) == 14


def test_every_achievement_is_reachable_by_playing():
    assert earned(fresh()) == []
    assert earned(pass_challenge("c1w1")) == ["first_pass", "cool_head"]      # that answer happens to run at Heat 0
    pass_all()
    for cid, data in challenges.BY_ID.items():                      # every Broken build, then every passing build
        run(cid, data["broken"])
    for cid, data in challenges.BY_ID.items():
        for code in calc.passing(data["rig"], data["req"]):
            run(cid, code)
    view = h("open")
    assert sorted(earned(view)) == sorted(achievements.IDS), [a for a in view["achievements"] if not a["earned"]]
    assert view["goals"] == [] and view["achievements_summary"]["earned"] == 14
    assert game.get_state()["achievements_earned"] == list(achievements.IDS)
    assert view["totals"]["builds"] == challenges.PASS_TOTAL and view["totals"]["parts"] == len(parts.BY_PART_ID)


def test_cool_head_and_light_load_have_a_home():
    heat = light = False
    for data in challenges.BY_ID.values():
        rows = calc.table(data["rig"])
        passes = calc.passing(data["rig"], data["req"])
        heat = heat or any(rows[c]["heat"] == 0 for c in passes)
        light = light or any(rows[c]["mass"] <= 5 for c in passes)
    assert heat and light


def test_nothing_is_lost_by_clearing_or_missing():
    fresh()
    view = pass_challenge("c1w1")
    before = earned(view)
    h("clear")
    run("c1w1", "0000")
    assert set(before) <= set(earned(h("open")))


def test_goals_are_three_unearned_achievements_nearest_first():
    fresh()
    view = pass_challenge("c1w1")
    assert len(view["goals"]) == 3 and not {g["id"] for g in view["goals"]} & set(earned(view))
    shares = [g["have"] / g["need"] for g in view["goals"]]
    assert shares == sorted(shares, reverse=True)
