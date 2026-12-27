"""Seed Trays' own rules: clue kinds, one answer per tray, sowing and the suggestions."""

import levels
import rules
import trays


def _all():
    return [level for chapter in levels.CHAPTERS for level in chapter["levels"]]


def test_every_tray_has_exactly_one_answer():
    for level in _all():
        assert trays.solutions(level, 3) == [level["solution"]], level["id"]


def test_no_clue_is_spare():
    for level in _all():
        for i in range(len(level["clues"])):
            fewer = dict(level, clues=level["clues"][:i] + level["clues"][i + 1:])
            assert len(trays.solutions(fewer, 2)) == 2, (level["id"], i)


def test_clue_kinds():
    level = {"cols": 3, "seeds": [], "beds": [{}] * 6}
    at = [0, 1, 5]
    assert trays.holds(level, {"t": "beside", "a": 0, "b": 1}, at) and trays.holds(level, {"t": "apart", "a": 0, "b": 2}, at)
    assert trays.holds(level, {"t": "left", "a": 0, "b": 2}, at) and trays.holds(level, {"t": "row", "a": 0, "b": 1}, at)
    assert trays.holds(level, {"t": "end", "a": 0}, at) and not trays.holds(level, {"t": "end", "a": 1}, at)
    assert trays.holds(level, {"t": "row", "a": 0, "b": 1}, [0, None, 2]) is None


def test_sowing_moving_and_lifting():
    level = levels.CHAPTERS[1]["levels"][0]
    work = rules.start(level)
    one = rules.move(level, work, {"do": "sow", "seed": 0, "bed": 2})[0]
    two = rules.move(level, one, {"do": "sow", "seed": 1, "bed": 2})[0]
    assert two["at"][0] is None and two["at"][1] == 2 and work["at"][0] is None
    assert rules.move(level, two, {"do": "lift", "bed": 2})[0] == work
    assert rules.move(level, work, {"do": "lift", "bed": 0})[0] is None
    assert rules.clean(level, {"at": [1, 1, None, None, None, None]}) is None


def test_the_suggestions_finish_even_after_a_wrong_packet():
    for level in (levels.CHAPTERS[2]["levels"][1], levels.CHAPTERS[3]["levels"][4]):
        wrong = next(b for b in range(len(level["beds"])) if b != level["solution"][0])
        work = rules.move(level, rules.start(level), {"do": "sow", "seed": 0, "bed": wrong})[0]
        for _ in range(30):
            if rules.solved(level, work):
                break
            step = rules.hint(level, work)
            bed = step["marks"]["beds"][0]
            if step["hint"].startswith("Take"):
                work = rules.move(level, work, {"do": "lift", "bed": bed})[0]
            else:
                work = rules.move(level, work, {"do": "sow", "seed": level["solution"].index(bed), "bed": bed})[0]
        assert rules.solved(level, work), level["id"]
