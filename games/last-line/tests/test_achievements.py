"""Milestone 9: achievements (all reachable, all numbered, written into the save) and the changelog."""

import json
import re
from pathlib import Path

import achievements
import bot
import campaign
import game
import progress
from helpers import ask, fresh

GAME_DIR = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
CHANGELOG = json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))["changelog"]


def test_the_manifest_matches_the_engine():
    assert [(a["id"], a["label"], a["description"]) for a in MANIFEST] == [(i, l, d) for i, l, d, _f, _n in achievements.ACHIEVEMENTS]
    assert len(set(achievements.IDS)) == len(achievements.IDS) == 18


def test_nothing_is_earned_at_the_start_and_everything_can_be():
    m = progress.Meta()
    assert achievements.earned(m) == []
    m.best_wave = 20
    m.stars = {level: 3 for level in campaign.ORDER}
    for key in progress.COUNT_KEYS:
        m.counts[key] = 1000
    assert achievements.earned(m) == list(achievements.IDS)
    assert all(a["have"] == a["need"] for a in achievements.view(m))


def test_playing_earns_them_and_the_save_carries_them():
    g = fresh()
    bot.play(g.run, waves=10)
    g.meta.load(g.meta.to_dict())
    assert "achievements_earned" not in fresh().to_dict()
    view = ask(g, action="open")
    assert view["achievements_summary"]["total"] == 18
    g2 = fresh()
    ask(g2, action="new", code="LASTLINE-K7F2Q")
    ask(g2, action="build", pad=ask(g2, action="open")["pads"][0]["cell"], kind="thorn")
    ask(g2, action="send")
    data = g2.to_dict()
    assert {"first_tower", "own_code"} <= set(data["achievements_earned"])
    other = game.Game()
    other.load(dict(data, achievements_earned=["every_star"]))       # never read back
    assert "every_star" not in other.to_dict()["achievements_earned"]


def test_the_endless_goals_are_reachable_by_plain_play():
    """Wave 20 on a fixed code (tests/test_balance.py plays it); here: ten waves, ten clean ones and a boar, through the engine's own counts."""
    g = fresh()
    ask(g, action="new", code="LASTLINE-K7F2Q")
    while not g.run.over and g.run.wave <= 20:
        for action in bot.shop(g.run):
            g.meta.bump("built" if action[0] == "build" else "upgraded")
        ask(g, action="send")
    assert {"wave_ten", "wave_twenty", "ten_perfect", "boar_down", "perfect_wave", "first_wave"} <= set(achievements.earned(g.meta))


def test_the_changelog_is_dated_newest_first():
    assert len(CHANGELOG) >= 3
    assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", e["date"]) and 40 < len(e["entry"]) < 900 for e in CHANGELOG)
    assert [e["date"] for e in CHANGELOG] == sorted((e["date"] for e in CHANGELOG), reverse=True)
