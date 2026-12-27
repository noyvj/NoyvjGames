"""Shelf Labels' own rules: the clue kinds, labelling, and a proof that every shelf has one answer and no clue that could be left out."""

import deduce
import levels
import rules


def test_every_shelf_has_one_answer_and_needs_every_note():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert deduce.solutions(level, limit=3) == [level["home"]], level["id"]
            for clue in level["clues"]:
                rest = [c for c in level["clues"] if c is not clue]
                assert len(deduce.solutions(level, rest)) == 2, (level["id"], clue)
            assert len({(j["colour"], j["smell"]) for j in level["jars"]}) == len(level["jars"])
            total += 1
    assert total == 20


def test_clue_kinds_and_their_words():
    level = {"jars": [{"colour": "amber", "smell": "rain"}, {"colour": "grey", "smell": "hay"}, {"colour": "amber", "smell": "hay"}],
             "herbs": [{"name": "a", "use": "one"}, {"name": "b", "use": "two"}, {"name": "c", "use": "three"}]}
    labels = [0, 1, 2]
    one, two = ["n", 0], ["u", 1]
    for clue, want in ((["colour", one, "amber"], True), (["not_smell", one, "rain"], False), (["left", one, two], True), (["next", two, one], True),
                       (["apart", one, ["n", 2]], True), (["end", two], False), (["inner", two], True)):
        assert deduce.holds(level, labels, clue) is want, clue
        assert deduce.words(level, clue).endswith(".")
    assert deduce.holds(level, [None, 1, 2], ["left", one, two]) is None
    assert deduce.words(level, ["left", two, one]) == "The herb used for two stands somewhere left of a."


def test_labelling_swapping_and_refusals():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    one, _ = rules.move(level, work, {"do": "put", "name": 2, "jar": 0})
    assert one["labels"] == [2, None, None, None] and work["labels"][0] is None
    moved, _ = rules.move(level, one, {"do": "put", "name": 2, "jar": 3})
    assert moved["labels"] == [None, None, None, 2]
    assert rules.move(level, one, {"do": "lift", "jar": 0})[0] == work
    for bad in ({"do": "put", "name": 2, "jar": 0}, {"do": "put", "name": 9, "jar": 0}, {"do": "put", "name": 0, "jar": True},
                {"do": "lift", "jar": 1}, {"do": "shake", "jar": 0}):
        assert rules.move(level, one, bad)[0] is None, bad
    assert rules.clean(level, {"labels": [0, 0, None, None]}) is None
    assert rules.solved(level, {"labels": level["home"]})
