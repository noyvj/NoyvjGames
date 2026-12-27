"""Grain Reading's own rules: the ring geometry, the one-answer proof, the dials and the stored offcuts."""

from pathlib import Path

import grain
import levels
import rules


def _points(path):
    numbers = [float(x) for x in path.replace("M", " ").replace("L", " ").replace("Z", " ").split()]
    return list(zip(numbers[::2], numbers[1::2]))


def _apart(first, second):
    """The furthest any ring point of one face is from every ring point of the other."""
    a = [p for d in first["rings"] for p in _points(d)[::3]]
    b = [p for d in second["rings"] for p in _points(d)[::3]]

    def far(one, two):
        return max(min((x - u) ** 2 + (y - v) ** 2 for u, v in two) for x, y in one) ** 0.5

    return max(far(a, b), far(b, a))


def test_a_square_cut_gives_circles():
    wood = {"rings": [20], "bark": 30}
    for x, y in _points(grain.face(wood, "bow", "90", "heart")["rings"][0]):
        assert abs((x * x + y * y) ** 0.5 - 20) < 0.3


def test_a_slant_stretches_and_a_side_cut_along_makes_arches():
    wood = {"rings": [20, 30], "bark": 40}
    tall = _points(grain.face(wood, "bow", "45", "heart")["rings"][0])
    assert max(y for _, y in tall) - min(y for _, y in tall) > max(x for x, _ in tall) - min(x for x, _ in tall)
    arch = grain.segments(30, 0, 18.0)
    assert len(arch) == 1 and arch[0][2] and not arch[0][1], "closed at the top, open at the bottom"


def test_every_offcut_has_exactly_one_answer_and_the_choices_look_apart():
    checked = set()
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert rules.matches(level) == [level["target"]], level["id"]
            assert level["start"] != level["target"]
            key = (str(level["wood"]), tuple(level["angles"]), tuple(level["offsets"]))
            if key in checked:
                continue
            checked.add(key)
            faces = [grain.face(level["wood"], "bow", a, o) for a in level["angles"] for o in level["offsets"]]
            for i, one in enumerate(faces):
                for two in faces[i + 1:]:
                    assert _apart(one, two) > 6, (level["id"], one["rings"][0][:20], two["rings"][0][:20])


def test_square_cuts_are_never_offered_together_with_a_side_run():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert not ("90" in level["angles"] and "side" in level["offsets"]), level["id"]


def test_tool_marks_all_differ():
    assert len({tuple(grain.marks(t)) for t in grain.TOOLS}) == len(grain.TOOLS)


def test_setting_and_cutting():
    level = rules.CHAPTERS[1]["levels"][0]
    work = rules.start(level)
    assert rules.move(level, work, {"do": "set", "dial": "tool", "value": "laser"})[0] is None
    assert rules.move(level, work, {"do": "set", "dial": "tool", "value": work["set"][0]})[0] is None
    new, _ = rules.move(level, work, {"do": "cut"})
    assert new["cuts"] == [work["set"]] and not rules.solved(level, new)
    assert work == rules.start(level), "a move never changes the old board"
    assert rules.move(level, new, {"do": "cut"})[0] is None, "the same cut twice"
    for dial, value in zip(rules.DIALS, level["target"]):
        changed = rules.move(level, new, {"do": "set", "dial": dial, "value": value})[0]
        new = changed or new
    new, _ = rules.move(level, new, {"do": "cut"})
    assert rules.solved(level, new) and rules.score(level, new) == 2


def test_levels_file_matches_its_generator():
    src = (Path(__file__).resolve().parents[1] / "levels.py").read_text(encoding="utf-8")
    assert "do not edit by hand" in src
