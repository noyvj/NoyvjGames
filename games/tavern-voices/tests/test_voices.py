"""Overheard at the Stove's own rules: reading habits from words, naming remarks, and a proof that every evening has one answer."""

import levels
import rules
import talk


def test_every_evening_has_one_answer_and_needs_every_habit():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert talk.solutions(level, limit=3) == [level["home"]], level["id"]
            for clue in level["clues"]:
                rest = [c for c in level["clues"] if c is not clue]
                assert len(talk.solutions(level, rest)) == 2, (level["id"], clue)
            assert len({talk.words(level, c) for c in level["clues"]}) == len(level["clues"])
            total += 1
    assert total == 20


def test_habits_are_read_from_the_words():
    assert talk.features("Who ate my cheese?") == {"question", "self", "food", "short"}
    assert talk.features("Cider's better when it's cold.") == {"food", "short"}
    assert talk.features("You'll want a coat tonight, mind.") == {"you", "mind"}
    assert talk.features("I counted seven crows on the roof.") == {"self", "number"}
    assert talk.features("If the thaw comes early we lose the ice road and the turnips both.") == {"weather", "food"}


def test_either_order_and_refusals():
    level = {"speakers": ["A", "B", "C"], "remarks": ["Who's there?", "Fine sun today.", "I'll be off, then."]}
    who = [0, 1, 2]
    assert talk.holds(level, who, ["before", 0, 2]) and talk.holds(level, who, ["next", 0, 1]) and not talk.holds(level, who, ["next", 1, 0])
    either = ["either", ["always", 0, "question"], ["always", 1, "question"]]
    assert talk.holds(level, who, either) and "Exactly one" in talk.words(level, either)
    assert talk.holds(level, [None, 1, 2], either) is None
    first = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(first)
    one, _ = rules.move(first, work, {"do": "put", "speaker": 1, "remark": 0})
    moved, _ = rules.move(first, one, {"do": "put", "speaker": 1, "remark": 3})
    assert moved["who"] == [None, None, None, 1] and work["who"][0] is None
    for bad in ({"do": "put", "speaker": 9, "remark": 0}, {"do": "put", "speaker": 0, "remark": True}, {"do": "lift", "remark": 1}, {"do": "x", "remark": 0}):
        assert rules.move(first, one, bad)[0] is None, bad


def test_the_how_to_text_says_a_mealtime_is_not_food_as_the_engine_reads_it():
    assert "food" not in talk.features("I mended four nets before breakfast.")
    assert "food" not in talk.features("Will it rain before supper, do you think?")
    assert any("breakfast or supper" in line and "not" in line for line in rules.ABOUT["how"])
