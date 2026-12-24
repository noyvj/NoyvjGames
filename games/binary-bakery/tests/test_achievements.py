"""Milestone 6: the fourteen achievements: the manifest matches the code, every one is reached by playing, none can be lost, each shows a number."""

import json
from pathlib import Path

import achievements
import game
import orders
import solver
from helpers import fresh, h, serve, serve_all, set_rows

GAME_DIR = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]


def earned_ids(view):
    return [a["id"] for a in view["achievements"] if a["earned"]]


def test_the_manifest_is_the_list_the_engine_uses():
    assert [(a["id"], a["label"], a["description"]) for a in MANIFEST] == [(i, l, d) for i, l, d, _f, _n in achievements.ACHIEVEMENTS]
    assert len(MANIFEST) == 14 and len(set(achievements.IDS)) == 14


def test_a_fresh_bakery_has_none_and_each_shows_a_number():
    v = fresh()
    assert v["achievements_summary"]["earned"] == 0 and "achievements_earned" not in game.get_state()
    assert all(a["have"] == 0 and a["need"] >= 1 for a in v["achievements"])
    assert earned_ids(serve("a1")) == ["first_bell"]


def test_every_achievement_is_reachable_by_playing():
    fresh()
    v = serve_all()                                         # every slip, first ring, fewest flips
    assert set(achievements.IDS) - set(earned_ids(v)) == {"practice_twenty", "second_opinion"}
    h("practice_start", seed="BINARYBAKERY-K7F2Q", trays=4)
    for _ in range(20):
        order = game.game.order
        set_rows(solver.nearest(order, game.game.work_of(order)["switches"]))
        assert h("ring")["ok"]
        h("next")
    h("slip", id="a1")
    h("clear")
    for _ in range(3):
        h("hint")
    v = h("open")
    assert earned_ids(v) == list(achievements.IDS) and v["achievements_summary"]["earned"] == 14 and not v["goals"]
    assert game.get_state()["achievements_earned"] == list(achievements.IDS)


def test_a_poor_first_go_never_locks_the_clean_ones_out():
    fresh()
    for order in orders.ALL[:10]:
        h("slip", id=order["id"])
        h("flip", row=0, i=0)
        h("flip", row=0, i=0)
        h("ring")                                           # wrong: nothing is on
        set_rows(solver.nearest(order, game.game.work_of(order)["switches"]))
        assert h("ring")["ok"]
    v = h("open")
    assert "right_first" not in earned_ids(v) and "quick_hands" not in earned_ids(v)
    for order in orders.ALL[:10]:
        v = serve(order["id"])                              # again, cleanly
    assert {"right_first", "quick_hands"} <= set(earned_ids(v))


def test_nothing_earned_is_ever_lost_by_playing_on():
    fresh()
    serve("a1")
    before = set(earned_ids(h("open")))
    h("clear")
    h("flip", row=0, i=0)
    h("ring")
    assert before <= set(earned_ids(h("open")))
