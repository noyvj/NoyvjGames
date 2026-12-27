"""Almanac Figures' own rules: the line geometry, joining and refusals, and that every figure has exactly one line with no rule to spare."""

import figure
import levels
import rules


def test_lines_that_cross_touch_or_overlap_are_found():
    assert figure.meet((0, 0), (2, 2), (0, 2), (2, 0))
    assert figure.meet((0, 0), (0, 3), (0, 2), (2, 2))          # touching
    assert not figure.meet((0, 0), (0, 3), (1, 0), (1, 3))
    stars = [[0, 0, 0], [0, 1, 0], [0, 2, 0], [2, 0, 0], [2, 2, 0]]
    assert not figure.clean_hop(stars, [0], 2)                  # passes through star 1
    assert figure.clean_hop(stars, [0], 1)
    assert not figure.clean_hop(stars, [0, 4, 1], 3)            # crosses the first line


def test_every_figure_has_exactly_one_line_and_no_spare_ring():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert figure.solutions(level, limit=3) == [level["answer"]], level["id"]
            for star in level["ringed"]:
                rest = [s for s in level["ringed"] if s != star]
                assert len(figure.solutions(dict(level, ringed=rest))) > 1, (level["id"], star)
            assert len({(s[0], s[1]) for s in level["stars"]}) == len(level["stars"]), level["id"]
            assert level["w"] <= 7, "7 columns of 44px fit a phone"
            total += 1
    assert total == 20


def test_joining_cutting_back_and_refusals():
    level = levels.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    one, _ = rules.move(level, work, {"do": "join", "star": level["answer"][1]})
    two, _ = rules.move(level, one, {"do": "join", "star": level["answer"][2]})
    assert two["line"] == level["answer"][:3] and work == rules.start(level)
    assert rules.move(level, two, {"do": "join", "star": level["answer"][2]})[0]["line"] == level["answer"][:2]
    assert rules.move(level, two, {"do": "join", "star": level["start"]})[0]["line"] == [level["start"]]
    for bad in ({"do": "join", "star": level["start"]}, {"do": "join", "star": 99}, {"do": "join", "star": True}, {"do": "throw", "star": 1}):
        assert rules.move(level, work, bad)[0] is None, bad
    assert rules.clean(level, {"line": [level["answer"][1]]}) is None
    assert rules.clean(level, {"line": level["answer"] + [level["answer"][0]]}) is None


def test_the_suggestion_points_at_the_next_right_star():
    level = levels.CHAPTERS[1]["levels"][0]
    words = rules.hint(level, {"line": level["answer"][:3]})
    assert words["marks"]["star"] == level["answer"][3]
