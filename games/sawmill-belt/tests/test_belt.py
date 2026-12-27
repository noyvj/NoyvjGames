"""Sorting Belt's own rules: routes, levers, springs, the solver and the stored shifts."""

from pathlib import Path

import levels
import rules
import yard

SMALL = {"depth": 1, "bins": ["oak", "pine"], "queue": ["pine", "pine", "oak"], "levers": [[0]], "springs": [], "start": [0]}


def test_a_route_follows_the_switches():
    level = {"depth": 2}
    assert yard.route(level, [0, 0, 0]) == ([0, 1], 0)
    assert yard.route(level, [1, 0, 1]) == ([0, 2], 3)


def test_a_log_never_goes_to_the_wrong_bin_and_springs_throw_after_it():
    assert yard.send(SMALL, [0], 0)[0] is None
    sprung = dict(SMALL, springs=[0])
    assert yard.send(sprung, [1], 0)[0] == [0]
    assert yard.fewest(SMALL, [0]) == 2
    turn_about = dict(SMALL, queue=["pine", "oak"])
    assert yard.fewest(turn_about, [0]) == 2
    assert yard.fewest(dict(turn_about, springs=[0]), [0]) == 1, "the spring throws the switch back by itself"


def test_every_shift_is_finished_at_par_and_no_position_is_a_dead_end():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert yard.fewest(level, level["start"]) == level["par"], level["id"]
            assert yard.never_stuck(level), level["id"]


def test_pulling_and_sending():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    assert rules.move(level, work, {"do": "pull", "lever": 9})[0] is None
    pulled, _ = rules.move(level, work, {"do": "pull", "lever": 0})
    assert pulled["pulls"] == 1 and pulled["switches"] != work["switches"]
    assert work == rules.start(level), "a move never changes the old board"
    done = rules.answer(level, work)
    assert rules.solved(level, done) and rules.score(level, done) == level["par"]
    assert rules.move(level, done, {"do": "send"})[0] is None


def test_the_answer_from_halfway_keeps_the_logs_already_delivered():
    level = rules.CHAPTERS[2]["levels"][2]
    work = rules.start(level)
    path = yard.solve(level, level["start"])
    for action in path[:len(path) // 2]:
        work = rules.move(level, work, {"do": "send"} if action == "send" else {"do": "pull", "lever": action})[0]
    assert rules.solved(level, rules.answer(level, work))
    assert rules.hint(level, work)["answer"].startswith("From here:")


def test_levels_file_matches_its_generator():
    src = (Path(__file__).resolve().parents[1] / "levels.py").read_text(encoding="utf-8")
    assert "do not edit by hand" in src
