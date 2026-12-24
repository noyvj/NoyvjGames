"""Milestone 5: the save contract (shared save widget): small, tolerant of old or broken data, and a loaded game carries on exactly."""

import json

import game
import progress
import run as run_mod
from helpers import ask, best_pad, defend, fresh


def reload(g):
    other = game.Game()
    other.load(json.loads(json.dumps(g.to_dict())))
    return other


def test_a_fresh_game_saves_as_nothing():
    assert fresh().to_dict() == {}
    g = fresh()
    ask(g, action="open")
    assert g.to_dict() == {}


def test_a_save_round_trips_and_the_game_carries_on_identically():
    g = fresh()
    ask(g, action="new", code="LASTLINE-K7F2Q")
    for _ in range(4):
        defend(g)
        ask(g, action="send")
    defend(g)
    data = g.to_dict()
    assert data["schema"] == 1 and data["run"]["seed"] == "LASTLINE-K7F2Q" and data["run"]["wave"] == 5 and data["meta"]["best_wave"] == 4
    other = reload(g)
    assert other.to_dict() == data
    mine, theirs = ask(g, action="send"), ask(other, action="send")
    assert mine == theirs


def test_saving_does_not_change_anything():
    g = fresh()
    defend(g)
    before = ask(g, action="open")
    assert g.to_dict() == g.to_dict()
    assert ask(g, action="open") == before


def test_a_purchase_this_turn_is_still_refundable_after_loading():
    g = fresh()
    pad = best_pad(ask(g, action="open"))["cell"]
    ask(g, action="build", pad=pad, kind="thorn")
    assert ask(reload(g), action="sell", pad=pad)["run"]["gold"] == 150


def test_a_finished_run_loads_finished():
    g = fresh()
    while not ask(g, action="send")["run"]["over"]:
        pass
    assert ask(reload(g), action="open")["run"]["over"] == "lost"


def test_broken_saves_never_block_play():
    for bad in (None, [], "x", 7, {"run": []}, {"run": {"seed": 5, "wave": "nine", "gold": -4, "lives": 999, "towers": [1], "over": "maybe"}},
                {"run": {"seed": "TIDE-AAAAA"}}, {"run": {"towers": {"nope": ["thorn", 1], "-3": ["thorn", 1], "25": ["cannon", 1], "26": ["thorn", 99]}}},
                {"meta": {"best_wave": -1, "stars": {"x": 3}, "counts": {"kills": "many", "junk": 1}}}, {"meta": 3, "run": 4}):
        g = game.Game()
        g.load(bad)
        view = ask(g, action="open")
        assert view["run"]["seed"] == run_mod.DEFAULT_SEED and view["run"]["lives"] == 20 and view["run"]["built"] == 0, bad
        assert view["run"]["wave"] == 1 and view["best_wave"] == 0


def test_the_save_widget_functions_accept_a_plain_dict():
    game.load_state({"meta": {"best_wave": 6}})
    assert game.get_state() == {"meta": {"best_wave": 6}, "schema": 1}
    game.load_state({})
    assert game.get_state() == {}


def test_counts_only_grow_and_every_wave_counts():
    g = fresh()
    defend(g)
    ask(g, action="send")
    counts = g.meta.counts
    assert counts["waves"] == 1 and counts["built"] >= 2 and counts["kills"] > 0 and counts["perfect"] in (0, 1)
    m = progress.Meta()
    m.load(g.meta.to_dict())
    assert m.counts == counts and m.best_wave == 1


def test_build_orders_are_kept_and_play_on_another_garden():
    g = fresh()
    assert not ask(g, action="save_order", slot="1")["ok"] and not ask(g, action="play_order", slot="1")["ok"]
    for p in sorted(ask(g, action="open")["pads"], key=lambda p: -p["cover"]["thorn"])[:2]:
        ask(g, action="build", pad=p["cell"], kind="thorn")
    assert ask(g, action="save_order", slot="1")["orders"]["1"] == "Thorn Bow, Thorn Bow"
    assert reload(g).meta.orders == g.meta.orders and not ask(g, action="save_order", slot="9")["ok"]
    ask(g, action="new", code="LASTLINE-K7F2Q")
    out = ask(g, action="play_order", slot="1")
    assert out["ok"] and out["run"]["built"] == 2 and out["run"]["gold"] == 50 and g.meta.counts["built"] == 4
    bad = game.Game()
    bad.load({"meta": {"orders": {"1": [["cannon", 1, 0], ["thorn", 9, 0], "x"], "2": [["thorn", 2, 0]], "7": []}}})
    assert bad.meta.orders == {"2": [["thorn", 2, 0]]}
