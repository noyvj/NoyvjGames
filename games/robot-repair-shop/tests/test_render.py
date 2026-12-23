"""The drawings: the robot figure and the patch bay."""

import re
import xml.etree.ElementTree as ET

import render
import render_bay
import robots
import rules
import view


def parse(svg):
    return ET.fromstring(svg)


def test_every_motion_marks_one_part_as_moved_and_the_side_matters():
    for motor in rules.MOTORS:
        left = render.robot_svg(10, 0, [(rules.motion(motor, "L"), False)], "x")
        right = render.robot_svg(10, 0, [(rules.motion(motor, "R"), False)], "x")
        parse(left)
        assert "moved" in left and "moved" in right and left != right, motor
    assert "moved" not in render.robot_svg(10, 0, [], "still")


def test_a_double_motion_is_written_x2_and_the_figure_has_a_label():
    svg = render.robot_svg(10, 1, [("wave-L", True)], 'Pip "waves"')
    assert ">x2<" in svg and "aria-label=\"Pip 'waves'\"" in svg


def test_each_shape_of_head_is_drawn():
    assert len({render.robot_svg(10, s, [], "x") for s in range(4)}) == 4


def test_the_bay_has_a_focusable_control_for_every_socket_and_port_and_a_cable_each():
    svg = render_bay.bay_svg(0, ["Hello", "A & B", "Look"], [2, 0, 1], {1: "inverter"}, "Pip patch bay")
    root = parse(svg)
    buttons = [e for e in root.iter() if e.get("role") == "button"]
    assert len(buttons) == 6 and all(e.get("tabindex") == "0" and e.get("aria-label") for e in buttons)
    assert len([e for e in root.iter() if (e.get("class") or "").startswith("rr-cable")]) == 3
    assert "Hello cable, plugged into port 3." in svg and "Port 2, inverter fitted." in svg and ">INV<" in svg


def test_cables_are_told_apart_by_dash_pattern_as_well_as_colour():
    assert len(set(render_bay.DASHES)) == len(render_bay.DASHES) == 6
    svg = render_bay.bay_svg(0, list("abcdef"), list(range(6)), {}, "t")
    assert len(set(re.findall(r'stroke-dasharray="([^"]*)"', svg))) == 6
    assert 'viewBox="0 0 320 %d"' % render_bay.height(6) in svg


def test_every_robot_draws_with_the_shared_labels():
    for robot in robots.ALL_ROBOTS:
        for k in range(len(robot.bays)):
            labels = view.socket_labels(robot, k)
            assert len(labels) == robot.n and len(set(labels)) == robot.n


def test_a_long_socket_label_goes_on_two_lines_and_a_short_one_stays_on_one():
    svg = render_bay.bay_svg(1, ["when the head moves", "Good night"], [0, 1], {}, "Back half")
    assert '>when the </tspan>' in svg and '>head moves</tspan>' in svg
    assert '>Good night</text>' in svg
