"""The ring layout: sixty rooms that do not overlap, cameras that hold their whole ring, state shown without colour."""

import re
import xml.etree.ElementTree as ET

import deeds
import render


def test_the_six_modules_sit_inside_the_picture_and_apart_from_each_other():
    centres = [render.module_centre(r) for r in range(6)]
    for i, (x, y) in enumerate(centres):
        assert render.OUTER <= x <= render.SIZE - render.OUTER and render.OUTER <= y <= render.SIZE - render.OUTER
        for a, b in centres[i + 1:]:
            assert (x - a) ** 2 + (y - b) ** 2 > (2 * render.OUTER) ** 2


def test_each_room_has_its_own_place_and_lies_in_its_rings_camera():
    seen = set()
    for room in deeds.ORDER:
        spot = tuple(round(v, 1) for v in render.room_spot(room))
        assert spot not in seen
        seen.add(spot)
        x, y, w, h = render.camera(deeds.ring_of(room))
        for px, py in render.room_points(room):
            assert x <= px <= x + w and y <= py <= y + h
    assert render.camera(None) == [0, 0, 600, 600]


def test_the_svg_is_well_formed_and_marks_state_by_more_than_colour():
    lit = {"r01", "r12"}
    svg = render.station_svg(lit, selected="r12", fresh={"r01"})
    root = ET.fromstring(svg)
    rooms = [g for g in root.iter("{http://www.w3.org/2000/svg}g") if g.get("data-room")]
    assert [g.get("data-room") for g in rooms] == list(deeds.ORDER)
    lamps = svg.count('class="ss-lamp"')
    assert lamps == 2 and 'class="ss-room lit fresh"' in svg and 'class="ss-room lit selected"' in svg
    assert len(re.findall(r'class="ss-room dark"', svg)) == 58
    assert "2 of 60 rooms lit" in svg
