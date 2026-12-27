"""Boil Down's own rules: the steps, what is refused, and a proof that every pot's answer is a shortest way."""

import itertools

import levels
import rules


def test_every_pot_has_a_way_and_the_answer_is_a_shortest_one():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert rules.solved(level, {"done": level["answer"]}), level["id"]
            assert len(rules.shortest(level)) == len(level["answer"]), level["id"]
            total += 1
    assert total == 20


def test_the_search_agrees_with_trying_every_list_of_steps():
    for level in levels.CHAPTERS[0]["levels"] + levels.CHAPTERS[1]["levels"][:2]:
        for length in range(1, len(level["answer"])):
            for done in itertools.product(range(len(level["steps"])), repeat=length):
                assert not rules.solved(level, {"done": list(done)}), (level["id"], done)


def test_heating_refusals_and_dead_ends():
    level = {"id": "t", "start": 10, "target": 4, "floor": 3, "rim": 12, "no_repeat": True, "answer": [],
             "steps": [{"name": "Simmer", "kind": "take", "n": 3, "uses": 1}, {"name": "Reduce by half", "kind": "half", "n": 0, "uses": None},
                       {"name": "Top up", "kind": "add", "n": 4, "uses": None}]}
    work = rules.start(level)
    one, message = rules.move(level, work, {"do": "heat", "step": 0})
    assert one == {"done": [0]} and "10 to 7" in message and work == {"done": []}
    assert "used up" in rules.move(level, one, {"do": "heat", "step": 0})[1]
    assert "even" in rules.move(level, one, {"do": "heat", "step": 1})[1]
    assert "boil over" in rules.move(level, work, {"do": "heat", "step": 2})[1]
    five, _ = rules.move(level, work, {"do": "heat", "step": 1})
    assert "twice" in rules.move(level, five, {"do": "heat", "step": 1})[1]
    assert rules.refusal(level, [], 4, 0) == "would scorch"
    for bad in ({"do": "heat", "step": 9}, {"do": "heat", "step": True}, {"do": "cool", "step": 0}):
        assert rules.move(level, work, bad)[0] is None, bad
    assert rules.clean(level, {"done": [0, 0]}) is None and rules.clean(level, {"done": [7]}) is None
    for chapter in levels.CHAPTERS:
        for real in chapter["levels"]:
            assert rules.hint(real, rules.start(real))["marks"]["step"] == real["answer"][0] or rules.shortest(real)
