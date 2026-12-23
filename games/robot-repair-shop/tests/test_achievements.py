"""The fourteen achievements: the manifest matches, every threshold is exact, and all of them are reached by playing the real engine actions on
every difficulty."""

import json
import re
from pathlib import Path

import pytest

import achievements
import game
import robots
import state
from test_friends import mend
from test_game_handle import ask

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
KIT = (GAME_DIR / "app-4-kit.js").read_text(encoding="utf-8")
BY_ID = {a[0]: a for a in achievements.ACHIEVEMENTS}


@pytest.fixture(autouse=True)
def fresh():
    game.difficulty = "normal"
    ask(action="reset")
    yield
    game.difficulty = "normal"
    ask(action="reset")


def earned_ids(v):
    return [a["id"] for a in v["achievements"] if a["earned"]]


def test_the_manifest_is_the_table_and_there_are_fourteen():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(a["id"], a["label"], a["description"]) for a in manifest] == [(i, l, d) for i, l, d, _f, _n in achievements.ACHIEVEMENTS]
    assert len(manifest) == 14 == achievements.TOTAL_ACHIEVEMENTS and len(set(achievements.IDS)) == 14


def test_each_threshold_is_exact():
    for aid, _label, _desc, fact, need in achievements.ACHIEVEMENTS:
        assert aid in achievements.earned({fact: need}), aid
        assert aid not in achievements.earned({fact: need - 1}), aid


def test_facts_are_read_from_the_shop():
    shop = state.Shop()
    assert achievements.earned(achievements.facts(shop)) == []
    shop.fixed = {r.id for r in robots.SHELVES[2]["robots"]}
    facts = achievements.facts(shop)
    assert facts["mirror"] == 6 and facts["stuck"] == 0 and facts["shelves"] == 1 and facts["chains"] == 0
    shop.door = ["pip"]
    assert achievements.facts(shop)["visits"] == 1


@pytest.mark.parametrize("level", ["easy", "normal", "hard"])
def test_playing_every_robot_and_letting_everyone_in_earns_all_fourteen(level):
    ask(action="difficulty", level=level)
    for rid in robots.ORDER:
        mend(rid)
        for visitor in list(game.shop.door):
            ask(action="visit", robot=visitor)
    ask(action="pick", robot="pip")
    ask(action="test")
    for visitor in list(game.shop.door):
        ask(action="visit", robot=visitor)
    v = ask(action="open")
    assert earned_ids(v) == list(achievements.IDS) and v["achievements_summary"]["earned"] == 14
    assert game.get_state()["achievements_earned"] == list(achievements.IDS)
    assert v["totals"]["gifts"] == 36


def test_a_first_repair_shows_up_at_once_and_a_visit_after_the_second():
    v = mend("pip")
    assert "first_repair" in earned_ids(v) and "right_first_time" in earned_ids(v) and "first_visit" not in earned_ids(v)
    assert "first_visit" in earned_ids(mend("button"))


def test_the_page_has_the_panel_with_hooks_and_never_toasts_on_load():
    for needle in ('id="achievements-panel"', 'id="achievements-list"', 'id="achievements-count"', 'id="achievements-toggle-button"',
                   "shared/achievement-share.js"):
        assert needle in HTML
    assert "data-achievement-id" in KIT and "data-achievement-label" in KIT and "A.knownEarned !== null" in KIT
    assert re.search(r'id="achievements-panel"[^>]*hidden', HTML)
