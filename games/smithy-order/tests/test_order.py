"""Hammer Order's own rules, and a proof by trying every order that each piece has a sound one and the answer walks the least."""

from itertools import permutations

import levels
import rules


def test_every_piece_has_a_sound_order_and_the_answer_walks_the_least():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            ways = [list(p) for p in permutations(range(len(level["steps"])))
                    if all(rules.rule_state(level, p, r) == "kept" for r in level["rules"])]
            assert 1 <= len(ways) <= 6 and level["answer"] in ways, level["id"]
            assert sorted(ways) == sorted(rules.sound(level)), level["id"]
            assert min(rules.walks(level, w) for w in ways) == rules.par(level), level["id"]
            total += 1
    assert total == 20


def test_rules_crack_wait_and_keep():
    level = {"id": "t", "steps": [{"name": n, "at": at} for n, at in (("Cut", "face"), ("Punch", "vise"), ("Bend", "horn"), ("Quench", "trough"))],
             "rules": [{"kind": "then", "a": 0, "b": 1, "why": "in one heat"}, {"kind": "within", "a": 1, "b": 3, "k": 2, "why": "soon"},
                       {"kind": "apart", "a": 1, "b": 2, "why": "rest"}, {"kind": "first", "a": 0, "why": "true"},
                       {"kind": "last", "a": 3, "why": "finish"}, {"kind": "before", "a": 0, "b": 2, "why": "tears"}], "answer": []}

    def state(order, i):
        return rules.rule_state(level, order, level["rules"][i])

    assert state([], 0) == "waiting" and state([0], 0) == "waiting" and state([0, 2], 0) == "broken" and state([1], 0) == "broken"
    assert state([0, 1, 2], 1) == "waiting" and state([1, 0, 2], 1) == "broken" and state([0, 1, 3], 1) == "kept"
    assert state([0, 1, 2], 2) == "broken" and state([2], 3) == "broken" and state([3, 0], 4) == "broken" and state([2], 5) == "broken"
    assert rules.walks(level, [0, 1, 2, 3]) == 3 and rules.sound(level) == []
    bad, message = rules.move(level, rules.start(level), {"do": "add", "step": 2})
    assert bad == {"order": [2]} and "cracks" in message
    assert rules.move(level, bad, {"do": "add", "step": 2})[0] is None
    assert rules.move(level, bad, {"do": "remove", "at": 0})[0] == {"order": []}
    for request in ({"do": "add", "step": 9}, {"do": "add", "step": True}, {"do": "remove", "at": 3}, {"do": "melt"}, {}):
        assert rules.move(level, rules.start(level), request)[0] is None, request
    assert rules.clean(level, {"order": [0, 0]}) is None and rules.clean(level, {"order": [4]}) is None


def test_the_suggestion_backs_out_of_a_dead_line():
    level = levels.CHAPTERS[2]["levels"][0]
    dead = next([i] for i in range(len(level["steps"])) if not rules.sound(level, [i], 1))
    assert rules.hint(level, {"order": dead})["marks"] == {"at": 0}
