"""Air Ways' own rules: turning, the one-answer solver, the stored plans, pins and the suggestions."""

import ducts
import levels
import rules


def test_turning_and_leaks():
    assert ducts.turn(ducts.N) == ducts.E and ducts.turn(ducts.W) == ducts.N and ducts.turn(ducts.N | ducts.S, 2) == ducts.N | ducts.S
    assert ducts.leaks([[ducts.E, ducts.W]]) == []
    assert len(ducts.leaks([[ducts.W, ducts.W]])) == 2
    assert ducts.reached([[ducts.E, ducts.W, 0]], [(0, 0)]) == [(0, 0), (0, 1)]


def test_every_plan_has_exactly_one_sound_layout():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            fans = rules._fans(level)
            assert ducts.solutions(level["ducts"], fans, limit=3) == [level["ducts"]], level["id"]
            rooms = sum(row.count("R") for row in level["map"])
            assert rooms and fans, level["id"]


def test_turning_pinning_and_the_turn_count():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    r, c = rules._cells(level)[0]
    pinned = rules.move(level, work, {"do": "pin", "r": r, "c": c})[0]
    assert rules.move(level, pinned, {"do": "turn", "r": r, "c": c})[0] is None
    four = work
    for _ in range(4):
        four = rules.move(level, four, {"do": "turn", "r": r, "c": c})[0]
    assert four["spin"] == work["spin"] and four["turned"] == 4
    assert rules.score(level, rules.answer(level, work)) == rules.par(level) > 0
    assert rules.score(level, rules.answer(level, four)) == rules.par(level) + 4


def test_the_suggestions_alone_set_a_whole_plan():
    for level in (rules.CHAPTERS[2]["levels"][1], rules.CHAPTERS[3]["levels"][4]):
        work = rules.start(level)
        for _ in range(200):
            if rules.solved(level, work):
                break
            r, c = rules.hint(level, work)["marks"]["cells"][0]
            work = rules.move(level, work, {"do": "turn", "r": r, "c": c})[0]
        assert rules.solved(level, work) and work["turned"] == rules.par(level), level["id"]
