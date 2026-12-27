"""Assay Bench's own rules: the balance that never gives a lucky answer, the minimax solver, the stored trays, pans and naming."""

import levels
import rules
import scales


def test_the_known_weighing_counts():
    def fewest(n, kind, std=0):
        return scales.depth(scales.state_of(scales.cases(n, kind), n + std), n + std)

    assert [fewest(3, "heavy"), fewest(9, "light"), fewest(10, "heavy"), fewest(27, "heavy"), fewest(28, "heavy")] == [1, 2, 3, 3, 4]
    assert fewest(12, "either") == 3 and fewest(13, "either") == 3


def test_the_balance_gives_the_hardest_possible_result():
    everything = scales.cases(3, "heavy")
    result, left = scales.weigh(everything, [0], [1], 3)
    assert result in (1, -1, 0) and len(left) == 1
    result, left = scales.weigh(scales.cases(9, "heavy"), [0], [1], 9)
    assert result == 0 and len(left) == 7, "one against one can never be lucky"


def test_best_play_finishes_every_tray_whatever_the_truth():
    """Every result of every best weighing still finishes in time, not only the one the balance picks."""
    def walk(level, cases, used):
        total = level["n"] + level["std"]
        if len({s for s, _ in cases}) <= 1:
            return used
        left, right = scales.best_weighing(cases, total)
        groups = {}
        for case in cases:
            groups.setdefault(scales.tip(case, left, right), []).append(case)
        return max(walk(level, group, used + 1) for group in groups.values())

    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert walk(level, scales.cases(level["n"], level["kind"]), 0) == level["par"] <= level["limit"], level["id"]


def test_pans_weighing_and_naming():
    level = rules.CHAPTERS[0]["levels"][2]
    work = rules.start(level)
    assert rules.move(level, work, {"do": "weigh"})[0] is None
    for sample in (0, 1, 1):
        work = rules.move(level, work, {"do": "put", "sample": sample})[0]
    assert work["pans"] == [[0], [1]]
    assert rules.move(level, work, {"do": "name", "sample": 0})[0] is None, "a guess is never accepted"
    work = rules.move(level, work, {"do": "weigh"})[0]
    assert work["weighs"] == [[[0], [1]]] and work["pans"] == [[], []]
    assert rules.clean(level, dict(work, named=3)) is None
    done = rules.answer(level, work)
    assert rules.solved(level, done) and rules.move(level, done, {"do": "put", "sample": 0})[0] is None


def test_the_weighing_limit_and_standards():
    level = rules.CHAPTERS[1]["levels"][1]
    work = rules.start(level)
    assert rules.move(level, work, {"do": "name", "sample": level["n"]})[0] is None
    for _ in range(level["limit"]):
        for sample in (0, level["n"], level["n"]):              # sample 1 left, the standard right
            work = rules.move(level, work, {"do": "put", "sample": sample})[0]
        work = rules.move(level, work, {"do": "weigh"})[0]
    for sample in (1, 2, 2):
        work = rules.move(level, work, {"do": "put", "sample": sample})[0]
    assert rules.move(level, work, {"do": "weigh"})[0] is None
    assert "Undo" in rules.hint(level, work)["hint"]


def test_the_suggestions_alone_finish_a_tray():
    for level in (rules.CHAPTERS[2]["levels"][4], rules.CHAPTERS[3]["levels"][3]):
        work = rules.start(level)
        for _ in range(10):
            marks = rules.hint(level, work)["marks"]
            if "name" in marks:
                work = rules.move(level, work, {"do": "name", "sample": marks["name"]})[0]
                break
            for sample in marks["left"]:
                work = rules.move(level, work, {"do": "put", "sample": sample})[0]
            for sample in marks["right"]:
                work = rules.move(level, work, {"do": "put", "sample": sample})[0]
                work = rules.move(level, work, {"do": "put", "sample": sample})[0]
            work = rules.move(level, work, {"do": "weigh"})[0]
        assert rules.solved(level, work) and rules.score(level, work) <= level["par"], level["id"]
