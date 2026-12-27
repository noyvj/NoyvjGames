"""The rules of the line, on small hand-made floors."""

import line
import parts

FLOOR = {"w": 5, "h": 3, "feeders": ((0, 1, "block"),), "dock": 4, "pillars": set()}
BELTS = {1: ("belt", 1), 2: ("belt", 1), 3: ("belt", 1)}


def run(layout, target="block", floor=FLOOR, **more):
    return line.run(floor, layout, target, **more)


def test_belts_carry_a_part_to_the_dock():
    result = run(BELTS)
    assert result["ok"] and result["delivered"] == ["block"] and not result["unused"]
    assert [c for c, _i in result["paths"][0]] == [0, 1, 2, 3, 4]


def test_a_machine_works_the_part_and_a_wrong_one_jams():
    assert run({1: ("saw", 1), 2: ("lathe", 1), 3: ("belt", 1)}, "wheel")["ok"]
    bad = run({1: ("press", 1), 2: ("belt", 1), 3: ("belt", 1)})
    assert not bad["ok"] and bad["cell"] == 1 and "cannot work" in bad["why"]


def test_paint_goes_on_anything():
    assert run({1: ("red", 1), 2: ("saw", 1), 3: ("blue", 1)}, "plank.blue")["ok"]


def test_the_ways_a_line_fails_are_each_explained():
    cases = (
        ({1: ("belt", 1)}, "nothing there"),
        ({1: ("belt", 0)}, "off the edge"),
        ({1: ("belt", 3)}, "nothing there"),
        ({1: ("belt", 1), 2: ("belt", 3)}, "faces the other way"),
        ({1: ("belt", 2), 6: ("belt", 1), 7: ("belt", 0), 2: ("belt", 3)}, "already carries"),
    )
    for layout, words in cases:
        result = run(layout)
        assert not result["ok"], layout
        assert words in result["why"] or layout == {1: ("belt", 3)}, (layout, result["why"])


def test_the_wrong_toy_is_refused_at_the_dock():
    result = run(BELTS, "plank")
    assert not result["ok"] and "order is for a plank" in result["why"]


def test_long_belts_and_throwers_jump():
    assert run({1: ("long", 1)})["ok"]
    assert run({1: ("thrower", 1), 3: ("belt", 1)})["ok"]
    walled = dict(FLOOR, pillars={2})
    assert run({1: ("thrower", 1), 3: ("belt", 1)}, floor=walled)["ok"]
    assert line.fits(walled, {}, 1, "long", 1), "a long belt cannot lie over a pillar"
    middle = run({1: ("belt", 2), 6: ("belt", 1), 5: ("long", 1)}, floor=dict(FLOOR, dock=None))
    assert not middle["ok"] and "middle of the long piece" in middle["why"]


def test_two_parts_meet_at_a_joiner():
    floor = {"w": 4, "h": 3, "feeders": ((0, 1, "block"), (8, 1, "block")), "dock": 7, "pillars": set()}
    layout = {1: ("saw", 1), 2: ("lathe", 2), 9: ("lathe", 1), 10: ("belt", 0), 6: ("joiner", 1)}
    result = line.run(floor, layout, "top")
    assert result["ok"], result["why"]
    waiting = line.run(floor, {1: ("saw", 1), 2: ("lathe", 2), 6: ("joiner", 1), 9: ("lathe", 1)}, "top")
    assert not waiting["ok"]


def test_two_lines_cannot_share_a_belt():
    floor = {"w": 4, "h": 3, "feeders": ((0, 1, "block"), (8, 1, "block")), "dock": 7, "pillars": set()}
    result = line.run(floor, {1: ("belt", 2), 9: ("belt", 0), 5: ("belt", 1), 6: ("belt", 1)}, "block")
    assert not result["ok"] and "already carries" in result["why"]


def test_two_different_paints_clash_at_a_joiner():
    assert parts.join("wheel.red", "peg") == "top.red" and parts.join("wheel.red", "peg.blue") is None
    assert parts.join("peg", "peg") is None


def test_designs_as_text_round_trip_and_reject_junk():
    code = line.encode({1: ("saw", 1), 2: ("long", 2)})
    floor = dict(FLOOR, h=4)
    assert line.decode(floor, code) == {1: ("saw", 1), 2: ("long", 2)}
    for junk in (None, 3, "1", "zz9", code + code, "0" + parts.TOOLS["belt"]["code"] + "1", "1?1"):
        assert line.decode(floor, junk) is None, junk
    assert line.decode(floor, code, ("belt",)) is None


def test_tool_codes_are_unique_and_stable():
    codes = [t["code"] for t in parts.TOOLS.values()]
    assert len(set(codes)) == len(codes)
    assert (parts.TOOLS["belt"]["code"], parts.TOOLS["long"]["code"], parts.TOOLS["thrower"]["code"], parts.TOOLS["joiner"]["code"]) == ("=", "+", "^", "j")
