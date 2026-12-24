"""Fourteen achievements: the manifest matches the code, and every one is reachable by playing through the page's own actions."""

import json
from pathlib import Path

import pytest

import achievements
import discoveries
import game
import jobs
from test_discoveries import CASES

GAME_DIR = Path(__file__).resolve().parent.parent


def do(**request):
    return json.loads(game.handle(json.dumps(request)))


def earned():
    return set(game.get_state().get("achievements_earned", []))


@pytest.fixture(autouse=True)
def fresh():
    do(action="reset")


def test_the_manifest_is_the_code():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(a["id"], a["label"], a["description"]) for a in manifest] == [a[:3] for a in achievements.ACHIEVEMENTS]
    assert len(manifest) == 14


def test_nothing_is_earned_on_a_fresh_bench():
    assert earned() == set() and do(action="open")["achievements_summary"]["earned"] == 0


def play_everything():
    # every kind of part, placed by hand (Parts Drawer Half, Drawer Full)
    import parts
    for kind in parts.PLACEABLE:
        do(action="place", kind=kind)
    do(action="wire", a="0a", b="1a")
    # a lamp that would burn out, then fixed (Too Much, First Glow)
    do(action="clear")
    for kind in ("battery", "lamp"):
        do(action="place", kind=kind)
    do(action="value", slot=0, value="12")
    do(action="value", slot=1, value="6")
    do(action="wire", a="0a", b="1a")
    do(action="wire", a="1b", b="0b")
    do(action="value", slot=1, value="12")
    # a capacitor charged with Step
    do(action="clear")
    for kind in ("battery", "resistor", "capacitor"):
        do(action="place", kind=kind)
    do(action="value", slot=1, value="1000")
    for a, b in (("0a", "1a"), ("1b", "2a"), ("2b", "0b")):
        do(action="wire", a=a, b=b)
    for _ in range(8):
        do(action="step")
    # every job through the hint ladder (First Job, Ten, Thirty, Second Opinion)
    for job in jobs.ALL:
        do(action="job", id=job["id"])
        for _ in range(3):
            do(action="hint")
        do(action="place_answer")
    # every discovery
    for name in discoveries.IDS:
        game.bench.board = __import__("board").from_text(CASES[name][0])
        do(action="open")


def test_every_achievement_is_reachable():
    play_everything()
    assert earned() == set(achievements.IDS), set(achievements.IDS) - earned()
    assert len(game.bench.found) == 20 and len(game.bench.jobs) == 30
    assert do(action="open")["wall"]["percent"] == 100


def test_earned_survives_a_save_round_trip():
    play_everything()
    data = json.loads(json.dumps(game.get_state()))
    do(action="reset")
    assert earned() == set()
    game.load_state(data)
    assert earned() == set(achievements.IDS)
