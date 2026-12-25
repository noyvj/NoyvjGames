"""Milestone 6: the manifest matches the engine, and every one of the 14 can be reached without a partner (test_game.py plays all of them)."""

import json
from pathlib import Path

import achievements
import jobs

GAME_DIR = Path(__file__).resolve().parent.parent


def test_the_manifest_is_the_engines_list():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(a["id"], a["label"], a["description"]) for a in manifest] == [(a[0], a[1], a[2]) for a in achievements.ACHIEVEMENTS]
    assert len(manifest) == 14


def test_the_kind_goals_fit_inside_the_authored_jobs():
    counts = {}
    for job_id in jobs.ORDER:
        for kind in jobs.kinds_of(job_id):
            counts[kind] = counts.get(kind, 0) + 1
    for _id, _label, _text, fact, need in achievements.ACHIEVEMENTS:
        if fact in jobs.KINDS:
            assert need <= counts[fact], fact
