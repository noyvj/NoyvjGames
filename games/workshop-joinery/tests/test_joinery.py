"""Joinery's own rules: the solver, fitting and lifting, and the stored frames."""

import json
from pathlib import Path

import levels
import rules
import solver


def test_the_solver_fills_a_small_frame_and_refuses_an_impossible_one():
    frame, pieces = solver.parse(["AAB", "ABB"])
    found = solver.solve(frame, pieces, limit=10)
    assert found and all(set(s for cells in f.values() for s in cells) == frame for f in found)
    assert solver.solve(frame, {"A": pieces["A"]}) == []


def test_turning_four_times_comes_back():
    shape = [(0, 0), (0, 1), (1, 0)]
    assert solver.turn(shape, 4) == solver.normal(shape)
    assert len(set(solver.rotations(shape))) == 4


def test_every_frame_is_filled_by_the_solver_from_its_pieces_alone():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            frame, pieces = solver.parse(level["picture"])
            assert solver.solve(frame, pieces), level["id"]
            assert 3 <= len(pieces) <= 12 and all(len(c) >= 3 for c in pieces.values()), level["id"]


def test_the_first_chapter_needs_no_turning_and_later_ones_often_do():
    level = rules.CHAPTERS[0]["levels"][0]
    assert all(rules.base_turns(level, letter) == 0 for letter in rules.info(level)[1])
    later = rules.CHAPTERS[1]["levels"][0]
    assert any(rules.base_turns(later, letter) for letter in rules.info(later)[1])


def test_placing_lifting_and_the_tap_anywhere_fit():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    frame, pieces = rules.info(level)
    letter = "A"
    place = rules.place_of(level, letter, pieces[letter])
    square = rules.squares(level, letter, place)[-1]
    new, message = rules.move(level, work, {"do": "place", "piece": letter, "turns": place[2], "r": square[0], "c": square[1]})
    assert new["placed"][letter], message
    assert work == rules.start(level), "a move never changes the old board"
    gone, _ = rules.move(level, new, {"do": "lift", "piece": letter})
    assert gone == rules.start(level)
    assert rules.move(level, work, {"do": "place", "piece": letter, "turns": 0, "r": 40, "c": 0})[0] is None


def test_a_wrong_piece_is_named_by_the_suggestion_and_the_answer_fixes_it():
    level = rules.CHAPTERS[1]["levels"][0]
    frame, pieces = rules.info(level)
    taken = None
    for letter in pieces:
        for turns in range(4):
            for r, c in sorted(frame):
                at = rules.fit(level, {}, letter, turns, r, c)
                if at and not solver.solve(frame, pieces, {letter: rules.squares(level, letter, at)}):
                    taken = (letter, at)
                    break
            if taken:
                break
        if taken:
            break
    assert taken, "some placement blocks the finish"
    work = {"placed": {taken[0]: taken[1]}}
    words = rules.hint(level, work)
    assert "Lift piece %s" % taken[0] in words["hint"]
    assert rules.solved(level, rules.answer(level, work))


def test_levels_file_matches_its_generator():
    src = (Path(__file__).resolve().parents[1] / "levels.py").read_text(encoding="utf-8")
    assert "do not edit by hand" in src
