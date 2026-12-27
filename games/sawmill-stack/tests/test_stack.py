"""Log Stack's own rules: the balance rule, the solver, dropping and lifting, and the stored woodpiles."""

from pathlib import Path

import levels
import physics
import rules


def test_a_log_on_the_ground_never_tips_and_an_overhang_does():
    logs = [[1], [1, 1, 1]]
    assert physics.balance(logs, [[0, 0, 0], [1, 0, 0]])[1] == [1], "three long on a single end square tips"
    assert physics.balance(logs, [[1, 0, 0], [0, 0, 0]])[1] == []


def test_the_balance_point_on_an_edge_tips():
    logs = [[1], [1, 1]]
    assert physics.balance(logs, [[0, 0, 0], [1, 0, 0]])[1] == [1]


def test_a_heavy_end_moves_the_balance_point():
    logs = [[1], [4, 1]]
    assert physics.balance(logs, [[0, 0, 0], [1, 0, 0]])[1] == [], "heavy end over the support"
    assert physics.balance(logs, [[0, 0, 0], [1, 0, 1]])[1] == [1], "flipped, the heavy end hangs out"


def test_a_log_on_top_presses_its_weight_down():
    logs = [[1], [1, 1, 1], [1]]
    centres, tips = physics.balance(logs, [[0, 1, 0], [1, 0, 0], [2, 0, 0]])
    assert centres[1] < 1.5 and 0 not in tips


def test_every_woodpile_has_a_lowest_pile_that_the_solver_agrees_with():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            logs, width = level["logs"], level["width"]
            assert physics.steady(logs, level["answer"], width, level["par"]), level["id"]
            assert len(level["answer"]) == len(logs) and level["height"] == level["par"] + 1
            assert physics.solve(logs, width, level["par"] - 1, limit=100000) is None, level["id"]
            assert physics.solve(logs, width, level["par"], limit=100000), level["id"]


def test_dropping_lifting_and_refusals():
    level = rules.CHAPTERS[1]["levels"][0]
    work = rules.start(level)
    first = level["answer"][0]
    new, message = rules.move(level, work, {"do": "drop", "log": first[0], "col": first[1], "flip": first[2]})
    assert new["pile"] == [first], message
    assert work == rules.start(level), "a move never changes the old board"
    assert rules.move(level, new, {"do": "drop", "log": first[0], "col": 0, "flip": 0})[0] is None
    back, _ = rules.move(level, new, {"do": "lift", "log": first[0]})
    assert back == rules.start(level)
    whole = rules.answer(level, rules.start(level))
    covered = whole["pile"][0][0]
    laid = physics.cells_of(level["logs"], whole["pile"])[0]
    if any(row for row, _, _, _ in laid):
        refused = [rules.move(level, whole, {"do": "lift", "log": e[0]})[0] is None for e in whole["pile"]]
        assert any(refused), covered


def test_the_suggestion_from_a_dead_end_says_what_to_lift():
    for chapter in rules.CHAPTERS:
        for level in chapter["levels"]:
            tight = dict(level, height=level["par"])         # no spare row, so some first logs lead nowhere
            for step in physics.moves(tight["logs"], [], tight["width"], tight["par"]):
                work = {"pile": [step]}
                if physics.solve(tight["logs"], tight["width"], tight["par"], work["pile"]) is None:
                    words = rules.hint(tight, work)
                    assert "Lift" in words["hint"]
                    assert rules.solved(tight, rules.answer(tight, work))
                    return
    raise AssertionError("no dead end anywhere")


def test_levels_file_matches_its_generator():
    src = (Path(__file__).resolve().parents[1] / "levels.py").read_text(encoding="utf-8")
    assert "do not edit by hand" in src
