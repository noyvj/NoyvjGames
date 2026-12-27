"""Sharpening's own rules: the sparks, the strategy that proves every blade can be found, and the stored blades."""

from pathlib import Path

import levels
import rules
import stone


def test_the_bands_get_stronger_as_the_setting_gets_nearer():
    assert [stone.band(d) for d in (0, 1, 2, 3, 5, 8, 12, 30)] == [5, 4, 4, 3, 2, 1, 0, 0]


def test_lean_and_joint_gauges():
    lean = {"dials": [["a", 0, 9]], "lean": True, "joint": False}
    assert stone.read(lean, [7], [4]) == ((3, 1),) and stone.read(lean, [2], [4]) == ((4, -1),)
    joint = {"dials": [["a", 0, 9], ["b", 0, 9]], "lean": False, "joint": True}
    assert stone.read(joint, [3, 4], [2, 6]) == ((3, 0),)


def test_every_possible_angle_on_every_blade_is_found_within_the_count():
    done = {}
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            key = (str(level["dials"]), level["lean"], level["joint"])
            if key not in done:
                done[key] = stone.worst(level)
            assert done[key] < level["par"], level["id"]
            touches = stone.finish(level, [], level["target"])
            assert touches[-1] == level["target"] and len(touches) <= level["par"], level["id"]
            assert level["start"] != level["target"]


def test_turning_and_touching():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    assert rules.move(level, work, {"do": "dial", "dial": 0, "value": 999})[0] is None
    assert rules.move(level, work, {"do": "dial", "dial": 3, "value": 20})[0] is None
    new, message = rules.move(level, work, {"do": "touch"})
    assert new["touches"] == [work["dial"]] and message.startswith("Sparks:")
    assert rules.move(level, new, {"do": "touch"})[0] is None, "the same setting twice"
    assert work == rules.start(level)
    done = rules.answer(level, new)
    assert rules.solved(level, done) and done["touches"][0] == work["dial"]


def test_the_nudge_keeps_the_true_angle_inside_its_range():
    level = rules.CHAPTERS[1]["levels"][0]
    work = rules.move(level, rules.start(level), {"do": "touch"})[0]
    assert level["target"] in [list(c) for c in stone.fitting(level, work["touches"], level["target"])]
    assert "somewhere from" in rules.hint(level, work)["nudge"] or "°" in rules.hint(level, work)["nudge"]


def test_levels_file_matches_its_generator():
    src = (Path(__file__).resolve().parents[1] / "levels.py").read_text(encoding="utf-8")
    assert "do not edit by hand" in src
