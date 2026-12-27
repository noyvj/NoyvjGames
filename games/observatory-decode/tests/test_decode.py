"""Loop Listener's own rules: laying snatches, clashes, static, and that every loop has exactly one reading."""

import levels
import loop
import rules


def test_cover_wraps_and_finds_disagreements():
    assert loop.cover(4, ["01", "01"], [0, 3]) is None
    assert loop.cover(4, ["01", "0?0"], [0, 3]) is None
    assert loop.cover(4, ["01", "00"], [0, 3]) == ["0", "1", "", "0"]
    assert loop.clash(4, ["01", "11"], [0, None], 1, 0) == 0
    assert loop.letters(["0", "1", "1", ""], 2, {"01": "A"}) == ["A", "·"]


def test_every_loop_has_exactly_one_reading_and_spells_its_message():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert loop.loops(level["size"], level["snatches"], limit=3) == {level["ring"]}, level["id"]
            assert loop.cover(level["size"], level["snatches"], level["answer_at"]) == list(level["ring"]), level["id"]
            assert "".join(loop.letters(list(level["ring"]), level["group"], level["key"])) == level["message"], level["id"]
            assert level["answer_at"][0] == 0 and len(set(level["snatches"])) == len(level["snatches"])
            assert level["id"].startswith("d") == any("?" in s for s in level["snatches"]), level["id"]
            total += 1
    assert total == 20


def test_placing_lifting_and_refusals():
    level = levels.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    one, _ = rules.move(level, work, {"do": "place", "snatch": 1, "at": level["answer_at"][1]})
    assert one["at"][1] == level["answer_at"][1] and work["at"][1] is None
    assert rules.move(level, one, {"do": "lift", "snatch": 1})[0] == work
    for bad in ({"do": "place", "snatch": 0, "at": 1}, {"do": "place", "snatch": 1, "at": 99}, {"do": "place", "snatch": True, "at": 1},
                {"do": "lift", "snatch": 2}, {"do": "throw", "snatch": 1}):
        assert rules.move(level, work, bad)[0] is None, bad
    assert rules.clean(level, {"at": [1] + [None] * (len(level["snatches"]) - 1)}) is None
