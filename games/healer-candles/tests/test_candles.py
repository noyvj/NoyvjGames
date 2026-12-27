"""Candle Evening's own rules: each custom, and a proof that every evening has exactly one order with no custom left idle."""

import itertools

import customs
import levels
import rules


def test_every_evening_has_exactly_one_order_and_needs_every_custom():
    total = 0
    for chapter in levels.CHAPTERS:
        for evening in chapter["levels"]:
            assert customs.solutions(evening) == [evening["answer"]], evening["id"]
            for i in range(len(evening["rules"])):
                rest = dict(evening, rules=evening["rules"][:i] + evening["rules"][i + 1:])
                assert len(customs.solutions(rest)) == 2, (evening["id"], i)
            assert rules.solved(evening, {"lit": evening["answer"]})
            total += 1
    assert total == 20


def test_judging_a_half_lit_table_never_calls_a_reachable_order_broken():
    for chapter in levels.CHAPTERS[:3]:
        for evening in chapter["levels"]:
            goal = evening["answer"]
            for k in range(len(goal) + 1):
                assert all(customs.judge(evening, r, goal[:k]) != "broken" for r in evening["rules"]), (evening["id"], k)


def test_the_search_agrees_with_trying_everything():
    for chapter in levels.CHAPTERS[:2]:
        for evening in chapter["levels"]:
            n = len(evening["candles"])
            assert [list(p) for p in itertools.permutations(range(n)) if customs.all_kept(evening, list(p))] == [evening["answer"]]


def test_lighting_putting_out_and_neighbours():
    evening = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(evening)
    one = rules.move(evening, work, {"do": "light", "candle": 2})[0]
    two = rules.move(evening, one, {"do": "light", "candle": 0})[0]
    assert work == {"lit": []} and rules.move(evening, two, {"do": "snuff", "candle": 2})[0] == work
    for bad in ({"do": "light", "candle": 2}, {"do": "snuff", "candle": 4}, {"do": "light", "candle": 9}, {"do": "light", "candle": True}, {"do": "blow"}):
        assert rules.move(evening, two, bad)[0] is None, bad
    assert rules.clean(evening, {"lit": [1, 1]}) is None and rules.clean(evening, {"lit": [7]}) is None
    ring = {"candles": [{"name": "a", "height": 1}] * 5, "ring": True}
    assert customs.beside(ring, 0, 4) and not customs.beside(dict(ring, ring=False), 0, 4)


def test_the_suggestion_counts_one_candle_in_the_singular():
    level = rules.CHAPTERS[0]["levels"][0]
    assert rules.hint(level, {"lit": level["answer"][:1]})["hint"].startswith("Your first candle is right.")
