"""The bay is drawn by the engine as an SVG string: every kind of cell and piece has a shape and a letter, never colour alone."""

import re
import xml.dom.minidom

import bays
import render
import rules


def svg_of(rows, door=None, line=""):
    spec = {"id": "t", "rows": rows}
    if door:
        spec["door"] = door
    b = rules.Bay(spec)
    state = rules.replay(b, line)[0][-1] if line else b.start
    return b, render.bay_svg(b, state, "label")


def test_every_authored_bay_draws_as_well_formed_svg_with_one_player_and_every_crate():
    for b in bays.ALL_BAYS:
        svg = render.bay_svg(b, b.start, "x")
        xml.dom.minidom.parseString(svg)
        assert svg.count('class="zg-player"') == 1 and svg.count('<g class="zg-crate') == len(b.start[1])
        assert 'viewBox="0 0 %d %d"' % (render.PAD * 2 + b.w * render.U, render.PAD * 2 + b.h * render.U) in svg


def test_crates_and_pads_carry_a_shape_and_a_letter_for_each_kind():
    rows = ["@....", "1.A..", "2.B..", "3.C..", "4.D.."]
    b, svg = svg_of(rows)
    for kind, letter in enumerate("ABCD"):
        assert ">%s</text>" % letter in svg
    assert "<circle" in render.crate_glyph(0) and "<rect" in render.crate_glyph(1)
    assert render.crate_glyph(2).count("<polygon") == 1 and render.crate_glyph(3).count("<polygon") == 1
    assert render.crate_glyph(2) != render.crate_glyph(3) and svg.count("zg-pad-outline") == 4


def test_a_loose_crate_has_no_tick():
    _b, loose = svg_of(["@....", ".1...", ".....", "...A.", "....."])
    assert "zg-tick" not in loose and 'class="zg-crate docked"' not in loose


def test_a_docked_crate_in_a_played_bay_is_ticked():
    b = bays.BY_ID["first-pallet"]
    state = rules.replay(b, b.line)[0][-1]
    svg = render.bay_svg(b, state)
    assert svg.count("zg-tick") == 1 and 'class="zg-crate docked"' in svg


def test_walls_posts_hatches_bumpers_and_doors_are_drawn_apart():
    rows = ["@#ohb", "1.A.=", ".....", ".....", "....."]
    b, svg = svg_of(rows, door="A")
    for needle in ("zg-wall", "zg-post", "zg-hatch", "zg-bumper", "zg-door-shut"):
        assert needle in svg, needle
    assert "zg-door-open" not in svg


def test_an_open_airlock_door_is_drawn_open():
    rows = ["@...=", "1..A.", ".....", ".....", "....."]
    b = rules.Bay({"id": "t", "rows": rows, "door": "A"})
    docked = (b.start[0], tuple(sorted([0 << rules.SHIFT | 8])))
    assert b.door_open(docked[1]) and "zg-door-open" in render.bay_svg(b, docked)


def test_the_label_is_escaped_and_ghosts_are_drawn_only_when_asked():
    b = bays.BY_ID["first-pallet"]
    svg = render.bay_svg(b, b.start, 'a "quote" <b>')
    assert "&quot;quote&quot;" in svg and "&lt;b&gt;" in svg and "zg-ghost" not in svg
    arrow = render.bay_svg(b, b.start, "x", {"first": "D", "path": []})
    assert "zg-ghost-arrow" in arrow and "zg-ghost-frame" in arrow and "zg-ghost-path" not in arrow
    path = render.bay_svg(b, b.start, "x", {"first": "D", "path": [b.start[0], b.start[0] + b.w * 2, b.start[0] + b.w * 2 + 1]})
    assert path.count("zg-ghost-dot") == 2 and re.search(r">2</text>", path)


def test_the_icon_is_a_small_decorative_svg():
    for kind in range(4):
        icon = render.icon(kind)
        assert icon.startswith("<svg") and 'aria-hidden="true"' in icon and ">%s</text>" % "ABCD"[kind] in icon
