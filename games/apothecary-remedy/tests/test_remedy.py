"""Remedy Book's own rules: the clue kinds, choosing and tasting, and a proof that every brew has one answer and no line that could be left out."""

import brew
import levels
import rules


def test_every_brew_has_one_answer_and_needs_every_line():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert brew.solutions(level, rules.EARLIER, limit=3) == [level["answer"]], level["id"]
            for clue in level["clues"]:
                rest = [c["c"] for c in level["clues"] if c is not clue]
                assert len(brew.solutions(level, rules.EARLIER, rest)) == 2, (level["id"], clue)
                assert brew.words(clue["c"], rules.EARLIER, rules.NAMES).endswith(".")
            total += 1
    assert total == 30


def test_the_later_chapters_build_on_earlier_pages():
    order = [lv["id"] for lv in rules.LEVELS]
    for chapter in levels.CHAPTERS[4:]:
        for level in chapter["levels"]:
            leans = [c["c"] for c in level["clues"] if c["c"][0] in ("like", "share")]
            assert len(leans) == 1 and order.index(leans[0][1]) < order.index(level["id"]), level["id"]


def test_clue_kinds():
    made = {"base": "moon water", "leaf": "sunsprig", "root": "sootroot"}
    earlier = {"x": {"base": "moon water", "leaf": "lampmoss", "root": "sootroot"}}
    for clue, want in ((["has", "sunsprig"], True), (["no", "sootroot"], False), (["one_of", "sunsprig", "ash tea"], True),
                       (["needs", "sunsprig", "ash tea"], False), (["never", "sunsprig", "sootroot"], False), (["slot", "base", "cool"], True),
                       (["not_fact", "sharp"], True), (["count", "warm", 2], True), (["same", "leaf", "root"], True),
                       (["differ", "base", "leaf"], True), (["like", "x", "leaf"], True), (["like", "x", "root"], False), (["share", "x", 2], True)):
        assert brew.holds(clue, made, earlier) is want, clue


def test_choosing_tasting_and_the_first_tasting():
    level = rules.LEVELS[0]
    work = rules.start(level)
    one, message = rules.move(level, work, {"do": "pick", "slot": 0, "item": level["answer"][0]})
    assert one["tries"] == 0 and "tasted" not in message and work == rules.start(level)
    two, message = rules.move(level, one, {"do": "pick", "slot": 1, "item": level["answer"][1]})
    assert two["tries"] == 1 and "tasted" in message and rules.solved(level, two) and rules.score(level, two) <= rules.par(level)
    assert rules.move(level, two, {"do": "drop", "slot": 1})[0] == {"pick": one["pick"], "tries": 1}
    for bad in ({"do": "pick", "slot": 0, "item": 9}, {"do": "pick", "slot": 7, "item": 0}, {"do": "pick", "slot": 0, "item": True},
                {"do": "drop", "slot": 1}, {"do": "stir", "slot": 0}):
        assert rules.move(level, one, bad)[0] is None, bad
    assert rules.clean(level, {"pick": [None, None], "tries": -1}) is None and rules.clean(level, {"pick": [0], "tries": 0}) is None
