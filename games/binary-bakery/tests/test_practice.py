"""Milestone 4: chapter 6 (letter cakes and hex icing), the Practice Counter and the finished first game."""

import json

import bakebook
import game
import orders
import practice
import solver
from helpers import fresh, h, serve_all, set_rows

CODE = "BINARYBAKERY-K7F2Q"


def test_the_game_is_complete_42_slips_and_48_bakes():
    assert orders.TOTAL == 42 and len(orders.CHAPTERS) == 6 and bakebook.TOTAL == 48
    fresh()
    v = serve_all()
    assert v["totals"]["served"] == 42 and v["book"]["made"] == 48


def test_letter_cakes_use_the_real_ascii_codes():
    cakes = [o for o in orders.ALL if o["kind"] == "letter"]
    assert len(cakes) == 4
    for order in cakes:
        for c, row in zip(order["word"], order["rows"]):
            assert "A" <= c <= "Z" and row["target"] == ord(c) == c.encode("ascii")[0]
            assert c in row["label"] and row["trays"] == (128, 64, 32, 16, 8, 4, 2, 1)
    fresh()
    card = dict((letter, code) for letter, code in h("slip", id="f1")["counter"]["card"]["cells"])
    assert card == {chr(n): n for n in range(65, 91)}


def test_icing_slips_are_checked_against_int_base_16():
    icings = [o for o in orders.ALL if o["kind"] == "hex"]
    assert len(icings) == 3
    for order in icings:
        first, second = order["rows"]
        assert first["target"] * 16 + second["target"] == int(order["code"], 16)
        assert first["trays"] == second["trays"] == (8, 4, 2, 1)
    fresh()
    card = h("slip", id="f2")["counter"]["card"]["cells"]
    assert card == [["%X" % v, v] for v in range(16)] and all(int(d, 16) == v for d, v in card)


def test_practice_slips_are_a_pure_function_of_the_code():
    for trays in practice.TRAY_CHOICES:
        queue = [practice.order(CODE, trays, i) for i in range(60)]
        assert queue == [practice.order(CODE, trays, i) for i in range(60)]
        targets = [o["target"] for o in queue]
        assert all(1 <= t <= practice.top(trays) for t in targets)
        assert all(a != b for a, b in zip(targets, targets[1:]))
        for order in queue:
            assert len(solver.solutions(order)) == 1
    assert [practice.order(CODE, 8, i)["target"] for i in range(20)] != [practice.order("BINARYBAKERY-ABCDE", 8, i)["target"] for i in range(20)]


def practise(count, trays=4):
    v = h("practice_start", seed=CODE, trays=trays)
    for _ in range(count):
        order = game.game.order
        set_rows(solver.nearest(order, game.game.work_of(order)["switches"]))
        v = h("ring")
        assert v["ok"] and v["counter"]["done"], v["message"]
        v = h("next")
    return v


def test_practice_counts_keeps_its_place_and_leaves_the_slips_alone():
    fresh()
    v = practise(3)
    assert v["counter"]["practice"] and v["counter"]["number"] == 4 and v["totals"]["practice"] == 3 and v["totals"]["served"] == 0
    assert v["practice"]["recent"] == [CODE] and CODE in v["counter"]["where"]
    v = h("slip", id="a2")
    assert not v["counter"]["practice"] and v["counter"]["id"] == "a2" and not v["practice"]["on"]
    v = h("practice_start", seed="binarybakery k7f2q", trays=4)
    assert v["counter"]["number"] == 4, "the same code carries on where it was"
    h("flip", row=0, i=0)
    saved = json.loads(json.dumps(game.get_state()))
    fresh()
    game.load_state(saved)
    assert game.get_state() == saved
    v = h("open")
    assert v["practice"]["on"] and v["counter"]["number"] == 4 and v["counter"]["rows"][0]["binary"] == "1000"
    assert h("practice_stop")["counter"]["id"] == "a2"


def test_practice_refuses_bad_codes_and_sizes_and_twenty_earns_the_achievement():
    fresh()
    for request in ({"seed": "", "trays": 4}, {"seed": "TIDE-K7F2Q", "trays": 4}, {"seed": CODE, "trays": 5}, {"seed": 3, "trays": 4}):
        v = h("practice_start", **request)
        assert not v["ok"] and v["message"] and not v["practice"]["on"]
    practise(20, trays=8)
    assert "practice_twenty" in game.get_state()["achievements_earned"]
    fresh()
    h("practice_start", seed=CODE, trays=6)
    for _ in range(3):
        h("hint")
    assert "second_opinion" in game.get_state()["achievements_earned"]
    assert h("set_answer")["ok"] and h("ring")["ok"]


def test_junk_practice_saves_are_dropped():
    for junk in ({"practice": {"seed": "x", "trays": 4}}, {"practice": {"seed": CODE, "trays": 7}}, {"practice": {"seed": CODE, "trays": "4"}},
                 {"practice": [1]}, {"practice": {"seed": CODE, "trays": 4, "index": -3, "rung": 9, "work": {"s": ["9"]}}}, {"seeds": "abc"}):
        game.load_state(junk)
        assert h("open")["ok"]
