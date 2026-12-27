"""Mend the Tool's own rules, and a proof by trying every arrangement that each tool has exactly one mend."""

import levels
import rules


def test_every_tool_has_exactly_one_mend_and_it_is_the_answer():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert rules.mends(level, 2) == [level["answer"]], level["id"]
            assert rules.solved(level, {"placed": level["answer"]}), level["id"]
            assert rules.clean(level, {"placed": level["answer"]}) == {"placed": level["answer"]}, level["id"]
            total += 1
    assert total == 20


def test_four_turns_bring_a_fragment_home():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            for piece in level["pieces"]:
                cells, edges = rules.turned(piece, 4)
                assert rules.turned(piece, 0) == (cells, edges)
                assert [list(c) for c in cells] == piece["cells"] and len(edges) == len(piece["edges"])


def test_fitting_refusing_and_lifting():
    level = {"id": "t", "shape": ["##", "##"], "answer": [[0, 0, 0, 0], [1, 0, 1, 0]],
             "pieces": [{"cells": [[0, 0], [0, 1]], "edges": [[0, 0, 2, "Z"], [0, 1, 2, "W"]]},
                        {"cells": [[0, 0], [0, 1]], "edges": [[0, 0, 0, "Z"], [0, 1, 0, "W"]]},
                        {"cells": [[0, 0], [0, 1]], "edges": [[0, 0, 0, "W"], [0, 1, 0, "Z"]]}]}
    work = rules.start(level)
    one, message = rules.move(level, work, {"do": "place", "piece": 0, "turn": 0, "r": 0, "c": 1})
    assert one == {"placed": [[0, 0, 0, 0]]} and "laid" in message and work == {"placed": []}
    assert "do not match" in rules.move(level, one, {"do": "place", "piece": 2, "turn": 0, "r": 1, "c": 0})[1]
    assert "smooth edge" in rules.move(level, work, {"do": "place", "piece": 0, "turn": 0, "r": 1, "c": 0})[1]
    assert "way" in rules.move(level, one, {"do": "place", "piece": 1, "turn": 0, "r": 0, "c": 0})[1]
    done, _ = rules.move(level, one, {"do": "place", "piece": 1, "turn": 0, "r": 1, "c": 0})
    assert rules.solved(level, done)
    assert rules.move(level, done, {"do": "lift", "piece": 0})[0] == {"placed": [[1, 0, 1, 0]]}
    assert rules.move(level, work, {"do": "lift", "piece": 0})[0] is None
    for bad in ({"do": "place", "piece": 0, "turn": 9, "r": 0, "c": 0}, {"do": "place", "piece": 0, "turn": 0, "r": "0", "c": 0},
                {"do": "place", "piece": 7, "turn": 0, "r": 0, "c": 0}, {"do": "melt", "piece": 0}, {}):
        assert rules.move(level, work, bad)[0] is None, bad
    assert rules.clean(level, {"placed": [[1, 0, 1, 0], [0, 0, 0, 0]]}) is None and rules.clean(level, {"placed": [[0, 0, -1, 0]]}) is None
