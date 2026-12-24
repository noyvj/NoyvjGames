"""Milestone 1 (and the content milestones after it): every slip is proved fillable by trying every switch setting."""

from itertools import product

import bits
import customers
import orders
import solver


def brute_rows(order):
    """An independent brute force, written here on purpose: every setting of every movable switch, judged from the numbers on the slip."""
    per_row = []
    for row in order["rows"]:
        options = []
        for s in product((0, 1), repeat=len(row["trays"])):
            if row["fixed"] is not None and s != tuple(row["fixed"]):
                continue
            if any(s[i] != v for i, v in row["stuck"].items()):
                continue
            made = sum(t * on for t, on in zip(row["trays"], s))
            if row["target"] is not None and made != row["target"]:
                continue
            if order["kind"] == "batch" and made not in order["bags"]:
                continue
            if order["kind"] == "add" and row["fixed"] is None and made != order["total"] - order["have"]:
                continue
            options.append(s)
        per_row.append(options)
    out = []
    for combo in product(*per_row):
        made = [sum(t * on for t, on in zip(r["trays"], s)) for r, s in zip(order["rows"], combo)]
        if order["kind"] == "batch" and sorted(made) != sorted(order["bags"]):
            continue
        if order["kind"] == "add" and sum(made) != order["total"]:
            continue
        out.append(combo)
    return out


def test_bits_basics():
    assert bits.powers(4) == (8, 4, 2, 1)
    assert bits.setting_of((8, 4, 2, 1), 13) == (1, 1, 0, 1) and bits.string((1, 1, 0, 1)) == "1101"
    assert bits.setting_of((8, 4, 2, 1), 16) is None
    for n in range(1, 9):
        trays = bits.powers(n)
        assert sorted(bits.value(trays, s) for s in bits.all_settings(n)) == list(range(1 << n))


def test_every_slip_can_be_filled_and_the_solver_agrees_with_an_independent_brute_force():
    for order in orders.ALL:
        found = solver.solutions(order)
        assert found, order["id"]
        assert sorted(found) == sorted(brute_rows(order)), order["id"]
        for answer in found:
            assert orders.filled(order, answer)
        assert not orders.filled(order, orders.start(order)), order["id"] + " is already filled before any flip"


def test_exact_broken_letter_and_icing_slips_have_exactly_one_answer():
    for order in orders.ALL:
        if order["kind"] in ("exact", "broken", "letter", "hex", "add"):
            assert len(solver.solutions(order)) == 1, order["id"]
        else:
            assert 1 <= len(solver.solutions(order)) <= 2, order["id"]


def test_fewest_flips_is_reachable_and_positive():
    for order in orders.ALL:
        assert solver.fewest(order) > 0, order["id"]


def test_every_number_on_a_slip_is_written_in_its_words():
    for order in orders.ALL:
        numbers = {"exact": [order.get("target")], "broken": [order.get("target")], "batch": list(order.get("bags", ())),
                   "add": [order.get("total"), order.get("have")]}.get(order["kind"], [])
        for n in numbers:
            assert str(n) in order["ask"], (order["id"], n)
        if order["kind"] == "letter":
            assert order["word"] in order["ask"], order["id"]
        if order["kind"] == "hex":
            assert order["code"] in order["ask"], order["id"]


def test_the_chapters_hold_seven_slips_each_and_every_customer_exists():
    assert [o["number"] for o in orders.ALL] == list(range(1, orders.TOTAL + 1))
    for chapter in orders.CHAPTERS:
        assert len(chapter["ids"]) == 7 and chapter["title"] and chapter["blurb"]
    for order in orders.ALL:
        assert order["customer"] in customers.BY_ID, order["id"]
        assert order["ask"] and order["thanks"]
    assert 38 <= len(customers.BY_ID) <= 44


def test_the_first_two_chapters_stay_inside_their_ranges():
    for oid in orders.CHAPTERS[0]["ids"]:
        assert orders.BY_ID[oid]["rows"][0]["trays"] == (8, 4, 2, 1) and 0 < orders.BY_ID[oid]["target"] <= 15
    for oid in orders.CHAPTERS[1]["ids"]:
        assert len(orders.BY_ID[oid]["rows"][0]["trays"]) == 6 and 15 < orders.BY_ID[oid]["target"] <= 63


def test_the_engine_uses_no_clock_and_no_randomness():
    from pathlib import Path
    for path in Path(__file__).resolve().parent.parent.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        for word in ("import random", "from random", "import time", "from time", "datetime", "secrets", "new_seed"):
            assert word not in text, (path.name, word)
