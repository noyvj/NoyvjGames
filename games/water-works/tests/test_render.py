"""The SVG pictures are well formed for every valley, bought or not, in both years, and every clickable thing names a real item."""

import xml.etree.ElementTree as ET

import layout
import model
import render
import valleys


def draw(valley, plan, year, ghosts=()):
    arrived, taken = model.flow(valley, plan["buy"], plan["dials"], year)
    return render.map_svg(valley, plan, taken, arrived, year, list(ghosts), valleys.ORDER.index(valley["id"]), 'A "map" & more'.replace("&", "and"))


def test_every_map_is_well_formed_and_clickable_items_exist():
    for valley in valleys.ALL:
        ids = {c[0] for c in valley["channels"]} | {p[0] for p in valley["parts"]}
        for plan in ({"buy": [], "dials": {}}, valley["fair"]):
            for year in model.YEARS:
                root = ET.fromstring(draw(valley, plan, year, ids))
                named = {g.get("data-item") for g in root.iter("g") if g.get("data-item")}
                assert named == ids, valley["id"]


def test_places_stay_inside_the_picture_and_apart():
    for valley in valleys.ALL:
        at = layout.places(valley)
        spots = list(at.values())
        for x, y in spots:
            assert 20 <= x <= 380 and 20 <= y <= 280, (valley["id"], at)
        for i, (x, y) in enumerate(spots):
            for x2, y2 in spots[i + 1:]:
                assert abs(x - x2) >= 40 or abs(y - y2) >= 40, (valley["id"], at)


def test_the_atlas_marks_each_stamp_with_its_own_shape():
    svg = render.atlas_svg(valleys.CHAPTERS, {"v01": 1, "v02": 2, "v03": 3}, [0], "map")
    ET.fromstring(svg)
    assert "○" in svg and "◐" in svg and "★" in svg and svg.count("ww-hex") == 36
