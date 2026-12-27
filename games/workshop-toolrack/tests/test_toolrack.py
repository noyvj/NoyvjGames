"""Tool Tidy's own rules: the tool shapes, the rack's rules, the search and the generated racks."""

import json

import levels
import rack
import rules


def test_turning_and_touching():
    assert rack.turn("three", 1) == ((0, 0), (1, 0), (2, 0))
    assert len({rack.turn("ell", t) for t in range(4)}) == 4 and len({rack.turn("block", t) for t in range(4)}) == 1
    assert rack.touching([(0, 0)], [(0, 1)]) and not rack.touching([(0, 0)], [(1, 1)])
    assert rack.connected([[(0, 0)], [(0, 2)], [(0, 1)]]) and not rack.connected([[(0, 0)], [(2, 2)]])


def test_each_rule_is_judged_on_what_hangs():
    level = {"rows": 3, "cols": 4, "blocked": [], "tools": [["Saw", "cut", "one", "HD"], ["Rule", "measure", "one", ""]]}
    assert not rack.rule_met(level, ["low"], {0: [(0, 0)]}) and rack.rule_met(level, ["low"], {0: [(2, 0)]})
    assert rack.rule_met(level, ["reach"], {0: [(1, 0)]}) and not rack.rule_met(level, ["reach"], {0: [(2, 0)]})
    assert not rack.rule_met(level, ["apart", "cut", "measure"], {0: [(1, 0)], 1: [(1, 1)]})
    assert rack.rule_met(level, ["sides", "cut"], {0: [(1, 3)]}) and not rack.rule_met(level, ["top"], {0: [(0, 1)]})
    assert not rack.rule_met(level, ["column", 2], {0: [(1, 2)]})


def test_every_stored_answer_keeps_every_rule_and_the_wish():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            work = rules.answer(level, rules.start(level))
            assert rules.solved(level, work) and rules.wish_met(level, work), level["id"]
            squares = [s for cells in level["answer"] for s in cells]
            assert len(squares) == len({tuple(s) for s in squares}), level["id"]


def test_the_search_finds_every_rack_tidy_with_and_without_the_wish():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            found = rack.solve(level, extra=[level["wish"]])
            assert found and all(rack.rule_met(level, r, found[0]) for r in level["rules"] + [level["wish"]]), level["id"]
            assert len(rack.solve(level, limit=2)) == 2, "there is more than one tidy way, so the wish means something"


def test_a_wrong_hanging_is_named_by_the_suggestion():
    level = rules.CHAPTERS[2]["levels"][0]
    name_count = len(level["tools"])
    for index in range(name_count):
        for r in range(level["rows"]):
            for c in range(level["cols"]):
                work, _ = rules.move(level, rules.start(level), {"do": "place", "tool": index, "turns": 0, "r": r, "c": c})
                if work and not rack.solve(level, rules.hung(level, work)):
                    words = rules.hint(level, work)
                    assert words["hint"].startswith("Take down") and words["marks"]["tool"] == index
                    assert rules.clean(level, json.loads(json.dumps(work))) == work
                    return
    raise AssertionError("no hanging spoils this rack")
