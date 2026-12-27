"""Scrap Crucible's own rules, and a proof by trying every sharing that each order can be filled and its best result is the fewest pieces."""

import itertools

import levels
import rules


def brute(level):
    spots = range(len(level["pots"]) + 1)
    for where in itertools.product(spots, repeat=len(level["scraps"])):
        if all(rules.pot_right(level, where, p) for p in range(len(level["pots"]))):
            yield list(where)


def test_every_order_can_be_filled_and_the_answer_uses_the_fewest_pieces():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert rules.solved(level, {"in": level["answer"]}), level["id"]
            assert min(rules.used(s) for s in rules.solutions(level)) == rules.par(level) < len(level["scraps"]), level["id"]
            total += 1
    assert total == 20


def test_the_search_agrees_with_trying_every_sharing():
    for level in [chapter["levels"][0] for chapter in levels.CHAPTERS]:
        assert sorted(rules.solutions(level)) == sorted(brute(level)), level["id"]


def test_putting_and_taking_refusals_and_marks():
    level = {"id": "t", "metals": ["copper", "tin"], "pots": [{"name": "Crucible A", "w": 6, "want": [[4, 5], [1, 2]]}],
             "scraps": [{"name": "Bent spoon", "m": [4, 0]}, {"name": "Old ladle", "m": [0, 2]}, {"name": "Door knob", "m": [3, 0]}],
             "answer": [1, 1, 0]}
    work = rules.start(level)
    one, message = rules.move(level, work, {"do": "put", "scrap": 2, "pot": 1})
    assert one == {"in": [0, 0, 1]} and "Crucible A" in message and work == {"in": [0, 0, 0]}
    assert "overfill" in rules.move(level, one, {"do": "put", "scrap": 0, "pot": 1})[1]
    assert "already" in rules.move(level, one, {"do": "put", "scrap": 2, "pot": 1})[1]
    assert rules.hint(level, one)["marks"] == {"scrap": 2}
    back, _ = rules.move(level, one, {"do": "put", "scrap": 2, "pot": 0})
    assert back == work
    for bad in ({"do": "put", "scrap": 9, "pot": 1}, {"do": "put", "scrap": 0, "pot": 2}, {"do": "put", "scrap": True, "pot": 1}, {}):
        assert rules.move(level, work, bad)[0] is None, bad
    assert rules.clean(level, {"in": [1, 1, 1]}) is None and rules.clean(level, {"in": [1, 0]}) is None
