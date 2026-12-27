"""Who Started It's own rules: how talk spreads, choosing starters, and a proof that every night has one answer."""

import levels
import rules
import spread


def test_every_night_has_one_answer_and_needs_every_clue():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert spread.solutions(level, limit=3) == [level["home"]], level["id"]
            for clue in level["clues"]:
                rest = [c for c in level["clues"] if c is not clue]
                assert len(spread.solutions(level, rest)) == 2, (level["id"], clue)
                assert clue[1] not in level["home"]
            assert len({(p["x"], p["y"]) for p in level["people"]}) == len(level["people"])
            assert all(0 <= p["x"] < 4 and 0 <= p["y"] < 4 for p in level["people"])
            total += 1
    assert total == 20


def _person(kind="plain"):
    return {"name": "x", "x": 0, "y": 0, "kind": kind}


def test_slow_quiet_and_the_juicier_rumour():
    line = {"people": [_person(), _person("slow"), _person(), _person("quiet"), _person()], "talks": [[0, 1], [1, 2], [2, 3], [3, 4]], "rumours": ["a"]}
    assert spread.spread(line, [0]) == [[0, 0], [0, 1], [0, 3], [0, 4], None]
    both = {"people": [_person(), _person(), _person()], "talks": [[0, 2], [1, 2]], "rumours": ["a", "b"]}
    assert spread.spread(both, [1, 0])[2] == [0, 1]
    assert spread.keeps(spread.spread(both, [1, 0]), ["heard", 2, 0]) and not spread.keeps(spread.spread(both, [1, 0]), ["not", 2, 0])
    assert spread.keeps([None], ["none", 0]) and spread.keeps([None], ["not", 0, 1]) and not spread.keeps([None], ["hour", 0, 1])
    assert spread.spread(both, [None, 0]) == [[1, 0], None, [1, 1]]


def test_choosing_and_refusals():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    one, _ = rules.move(level, work, {"do": "put", "rumour": 0, "person": 2})
    two, _ = rules.move(level, one, {"do": "put", "rumour": 1, "person": 2})
    assert two["starts"] == [None, 2] and work["starts"] == [None, None]
    for bad in ({"do": "put", "rumour": 5, "person": 0}, {"do": "put", "rumour": 0, "person": True}, {"do": "lift", "rumour": 1}, {"do": "x", "rumour": 0}):
        assert rules.move(level, one, bad)[0] is None, bad
    assert rules.clean(level, {"starts": [1, 1]}) is None
