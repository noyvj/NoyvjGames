"""Shoring's own rules: spans, the fewest-props solver, the stored maps, standing props and the suggestions."""

from itertools import combinations

import levels
import rules
import spans


def test_spans_are_broken_by_rock_and_props():
    tunnels = ["....#.", "######"]
    assert spans.long_spans(tunnels, 3, set()) == [[(0, 0), (0, 1), (0, 2), (0, 3)]]
    assert spans.long_spans(tunnels, 3, {(0, 2)}) == []
    assert spans.fewest(["x...x"], 1) == {(0, 1), (0, 3)}
    assert spans.fewest(["xxx"], 2) is None


def test_the_solver_agrees_with_trying_every_set():
    for tunnels, limit in ((["...", ".#.", "..."], 2), (["....", "..#.", "....", "#..."], 2)):
        open_ = [(r, c) for r, row in enumerate(tunnels) for c, ch in enumerate(row) if ch == "."]
        brute = next(n for n in range(len(open_) + 1) if any(not spans.long_spans(tunnels, limit, set(s)) for s in combinations(open_, n)))
        assert len(spans.fewest(tunnels, limit)) == brute


def test_every_gallery_has_its_fewest_props_proved():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert len(spans.fewest(level["map"], level["span"])) == len(level["solution"]) <= level["stock"], level["id"]
            assert rules.solved(level, rules.answer(level, rules.start(level))), level["id"]


def test_props_rock_rails_and_an_empty_cart():
    level = rules.CHAPTERS[3]["levels"][0]
    work = rules.start(level)
    cells = {ch: [(r, c) for r, row in enumerate(level["map"]) for c, x in enumerate(row) if x == ch] for ch in "#.x"}
    for ch in "#x":
        r, c = cells[ch][0]
        assert rules.move(level, work, {"do": "prop", "r": r, "c": c})[0] is None
    for r, c in cells["."][:level["stock"]]:
        work = rules.move(level, work, {"do": "prop", "r": r, "c": c})[0]
    r, c = cells["."][level["stock"]]
    assert rules.move(level, work, {"do": "prop", "r": r, "c": c})[0] is None
    back = rules.move(level, work, {"do": "prop", "r": cells["."][0][0], "c": cells["."][0][1]})[0]
    assert len(back["props"]) == level["stock"] - 1


def test_the_suggestions_finish_even_after_bad_props():
    for level in (rules.CHAPTERS[1]["levels"][0], rules.CHAPTERS[2]["levels"][3]):
        work = rules.start(level)
        tunnels = [(r, c) for r, row in enumerate(level["map"]) for c, x in enumerate(row) if x == "."]
        for r, c in tunnels[-level["stock"]:]:
            work = rules.move(level, work, {"do": "prop", "r": r, "c": c})[0]
        for _ in range(60):
            if rules.solved(level, work):
                break
            r, c = rules.hint(level, work)["marks"]["cells"][0]
            work = rules.move(level, work, {"do": "prop", "r": r, "c": c})[0]
        assert rules.solved(level, work), level["id"]
