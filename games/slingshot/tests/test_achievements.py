"""The fourteen achievements: manifest equals table, every one is reachable by plain play (on every difficulty), none reads the level, the save writes a
write-only projection, and the page shows them."""

import json
import re
from pathlib import Path

import achievements
import game as game_module
import missions
import pytest

from .pagefiles import app_text

GAME_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def fresh():
    game_module.handle(json.dumps({"action": "reset"}))
    game_module.handle(json.dumps({"action": "difficulty", "level": "normal"}))
    yield
    game_module.handle(json.dumps({"action": "reset"}))
    game_module.handle(json.dumps({"action": "difficulty", "level": "normal"}))


def do(**request):
    return json.loads(game_module.handle(json.dumps(request)))


def play(mid):
    do(action="pick", mission=mid)
    do(action="plan_clear")
    ref = missions.BY_ID[mid]["ref"]
    for b in ref["burns"]:
        do(action="burn_add", **b)
    for body, dv in ref["pass"].items():
        do(action="pass_set", body=body, dv=dv)
    return do(action="fly")


def earned(v=None):
    v = v or do(action="open")
    return [a["id"] for a in v["achievements"] if a["earned"]]


def test_there_are_fourteen_and_the_manifest_equals_the_table():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert len(achievements.ACHIEVEMENTS) == 14 and len(set(achievements.IDS)) == 14
    assert [(m["id"], m["label"], m["description"]) for m in manifest] == [(i, label, d) for i, label, d, _f, _n in achievements.ACHIEVEMENTS]


def test_the_plans_names_are_all_there():
    labels = [a[1] for a in achievements.ACHIEVEMENTS]
    for name in ("First Flight", "Near Neighbour", "Red Neighbour", "Ten Moons", "Twenty Moons", "All Thirty-Six", "Slingshot", "Double Assist", "Thrifty",
                 "Frugal Fleet", "Four Giants", "The Ringed One", "Far Shore", "Scrubber"):
        assert name in labels, name


def test_a_fresh_game_has_none_and_every_row_shows_a_number_to_reach():
    v = do(action="open")
    assert earned(v) == [] and all(a["have"] == 0 and a["need"] >= 1 and a["description"] for a in v["achievements"])
    assert "achievements_earned" not in game_module.get_state()


def test_each_achievement_arrives_with_exactly_what_it_asks_for():
    do(action="pick", mission="c1m1")
    do(action="burn_add", t=1, head=0, dv=0.1)
    do(action="fly")
    assert earned() == ["first_flight"]
    play("c1m1")
    assert earned() == ["first_flight", "near_neighbour"]
    play("c2m1")
    assert "red_neighbour" in earned()
    play("c3m5")
    assert "slingshot" in earned() and "double_assist" not in earned()
    play("c3m6")
    assert "double_assist" in earned()
    for mid in ("c4m3", "c4m4", "c4m5"):
        play(mid)
    assert "four_giants" not in earned()
    play("c4m6")
    assert "four_giants" in earned()
    assert "ringed_one" not in earned() and "far_shore" not in earned()
    play("c5m3")
    play("c5m6")
    assert "ringed_one" in earned() and "far_shore" in earned()


def test_thrifty_counts_missions_at_or_under_the_reference_fuel_and_a_dearer_win_does_not_count():
    for mid in ("c1m1", "c1m2", "c1m3", "c1m4"):
        play(mid)
    assert [a for a in do(action="open")["achievements"] if a["id"] == "thrifty"][0]["have"] == 4
    do(action="pick", mission="c1m5")
    ref = missions.BY_ID["c1m5"]["ref"]
    for b in ref["burns"]:
        do(action="burn_add", **b)
    do(action="pass_set", body="moon", dv=ref["pass"]["moon"] - 0.05)
    v = do(action="fly")
    assert v["just"] is not None and [a for a in v["achievements"] if a["id"] == "thrifty"][0]["have"] == 4       # done, but over the reference fuel
    assert earned(v) == ["first_flight", "near_neighbour"]


def test_the_scrubber_counts_slider_uses_up_to_a_hundred():
    for _ in range(4):
        do(action="scrub", n=25)
    assert "scrubber" in earned()
    assert [a for a in do(action="open")["achievements"] if a["id"] == "scrubber"][0]["have"] == 100


@pytest.mark.parametrize("level", ["easy", "normal", "hard"])
def test_every_achievement_can_be_earned_by_plain_play_on_every_difficulty(level):
    """The reachability proof: fly every mission's reference plan through the real actions and use the slider; all fourteen are earned."""
    do(action="difficulty", level=level)
    for mid in missions.ORDER:
        assert play(mid)["just"] is not None, mid
    for _ in range(4):
        do(action="scrub", n=25)
    v = do(action="open")
    assert sorted(earned(v)) == sorted(achievements.IDS) and all(a["have"] == a["need"] for a in v["achievements"])


def test_the_save_writes_a_projection_that_load_never_reads_back():
    play("c1m1")
    state = game_module.get_state()
    assert state["achievements_earned"] == ["first_flight", "near_neighbour"]
    forged = {"schema": 1, "achievements_earned": list(achievements.IDS)}
    game_module.load_state(forged)
    assert earned() == [] and "achievements_earned" not in game_module.get_state()
    game_module.load_state(json.loads(json.dumps(state)))
    assert earned() == ["first_flight", "near_neighbour"]


def test_no_achievement_reads_the_difficulty():
    source = (GAME_DIR / "achievements.py").read_text(encoding="utf-8")
    assert "difficulty" not in source.replace("the level changes only how", "").split('"""', 2)[2]


def test_the_page_has_the_panel_the_toolbar_button_and_the_toast_wiring():
    html = (GAME_DIR / "index.html").read_text(encoding="utf-8")
    app = app_text()
    for ident in ("achievements-panel", "achievements-toggle-button", "achievements-list", "achievements-count"):
        assert 'id="%s"' % ident in html, ident
    assert "Achievement unlocked: " in app and "knownEarned" in app and "achievement-share.js" in html
    assert re.search(r"knownEarned = null; A\.missionShown", app)        # loading a save never toasts
