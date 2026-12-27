"""Colour of Heat's own rules, and a proof by exhaustive search that every piece's answer burns the least coal there is."""

import levels
import rules


def every_way(level, done=()):
    if len(done) == len(level["stages"]):
        yield list(done)
        return
    for h in range(len(rules.COLOURS)):
        if rules.replay(level, list(done) + [h]) is not None:
            yield from every_way(level, tuple(done) + (h,))


def test_every_piece_has_a_way_and_the_answer_burns_the_least():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert rules.solved(level, {"work": level["answer"]}), level["id"]
            assert rules.best(level)[0] == rules.par(level) < level["budget"], level["id"]
            total += 1
    assert total == 20


def test_the_search_agrees_with_trying_every_way():
    for level in [chapter["levels"][i] for chapter in levels.CHAPTERS for i in (0, 1)]:
        assert min(rules.replay(level, way)[1] for way in every_way(level)) == rules.par(level), level["id"]


def test_colours_costs_refusals_and_dead_ends():
    level = {"id": "t", "budget": 9, "fine": [3, 1], "answer": [],
             "stages": [{"name": "Draw", "lo": 3, "hi": 4, "cool": 1}, {"name": "Bend", "lo": 2, "hi": 5, "cool": 7},
                        {"name": "Temper", "lo": 1, "hi": 1, "cool": 1}]}
    work = rules.start(level)
    assert "too cold" in rules.move(level, work, {"do": "work", "heat": 2})[1]
    assert "too hot" in rules.move(level, work, {"do": "work", "heat": 5})[1]
    one, message = rules.move(level, work, {"do": "work", "heat": 4})
    assert one == {"work": [4]} and "6 coal" in message and work == {"work": []}
    assert "coarsen" in rules.move(level, one, {"do": "work", "heat": 4})[1]
    assert "hotter" in rules.move(level, one, {"do": "work", "heat": 2})[1]
    two, message = rules.move(level, one, {"do": "work", "heat": 3})
    assert "no coal needed" in message and rules.replay(level, two["work"])[0] == 0
    three, _ = rules.move(level, two, {"do": "work", "heat": 1})
    assert rules.solved(level, three) and rules.score(level, three) == 9
    assert rules.move(level, three, {"do": "work", "heat": 1})[0] is None
    assert rules.best(level) == (8, [3, 2, 1]) and rules.best(dict(level, budget=7)) is None
    for bad in ({"do": "work", "heat": 9}, {"do": "work", "heat": True}, {"do": "quench", "heat": 3}, {}):
        assert rules.move(level, work, bad)[0] is None, bad
    assert rules.clean(level, {"work": [7]}) is None and rules.clean(level, {"work": [4, 3, 1, 1]}) is None
