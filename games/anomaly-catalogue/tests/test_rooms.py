"""The proofs. Every room's declared anomaly list is exactly what a comparer finds between the two frames, nothing else differs, and every one can be seen
and tapped on a small screen."""

import itertools
import json
import re
from pathlib import Path

import compare
import draw
import rooms
import scene
import words

GAME_DIR = Path(__file__).resolve().parent.parent
LAYER = {"c": "back", "w": "back", "d": "back", "f": "front", "s": "surface"}


def box(obj):
    return (obj["x"], obj["y"], obj["w"], obj["h"])


def test_the_building_is_24_rooms_on_six_floors_with_3_to_6_anomalies_each():
    assert len(rooms.ALL) == 24 and len(set(rooms.ORDER)) == 24
    for floor in range(1, 7):
        assert len(rooms.on_floor(floor)) == 4
    assert all(3 <= len(r["changes"]) <= 6 for r in rooms.ALL)
    assert rooms.TOTAL == sum(len(r["changes"]) for r in rooms.ALL) == 105
    assert [a["number"] for a in rooms.everything()] == list(range(1, 106))
    assert {a["kind"] for a in rooms.everything()} == set(scene.KINDS)


def test_the_comparer_finds_exactly_the_declared_anomalies():
    for rm in rooms.ALL:
        last, now = scene.frames(rm)
        declared = {c["id"]: c["kind"] for c in rm["changes"]}
        assert len(declared) == len(rm["changes"]), rm["id"]
        assert compare.diff(last, now) == declared, rm["id"]


def test_nothing_else_differs_in_the_drawings():
    for rm in rooms.ALL:
        last, now = scene.frames(rm)
        a = {o["id"]: scene.obj_svg(o) for o in last}
        b = {o["id"]: scene.obj_svg(o) for o in now}
        assert len(a) == len(last) and len(b) == len(now), rm["id"]
        differs = {i for i in set(a) | set(b) if a.get(i) != b.get(i)}
        assert differs == {c["id"] for c in rm["changes"]}, rm["id"]


def test_a_difference_is_never_only_a_colour():
    def shapes_only(obj):
        return re.sub(r' (fill|stroke)="[^"]*"', "", scene.obj_svg(obj))

    for anomaly in rooms.everything():
        a, b = anomaly["last"], anomaly["now"]
        if a and b:
            assert shapes_only(a) != shapes_only(b), (anomaly["room"], anomaly["id"])


def test_moves_are_big_enough_to_see():
    for anomaly in rooms.everything():
        if anomaly["kind"] == "moved":
            a, b = anomaly["last"], anomaly["now"]
            assert abs(a["x"] - b["x"]) + abs(a["y"] - b["y"]) >= 20, anomaly["id"]


def test_tap_boxes_are_big_inside_the_room_and_never_overlap():
    for rid in rooms.ORDER:
        found = rooms.anomalies(rid)
        for anomaly in found:
            for x, y, w, h in anomaly["rects"]:
                assert w >= scene.HIT_MIN and h >= scene.HIT_MIN and x >= 0 and y >= 0 and x + w <= scene.W and y + h <= scene.H, (rid, anomaly["id"])
        for one, two in itertools.combinations(found, 2):
            assert not any(scene.overlap(r, s) for r in one["rects"] for s in two["rects"]), (rid, one["id"], two["id"])


def test_a_tap_box_is_at_least_44_screen_pixels_on_the_smallest_frame():
    assert scene.HIT_MIN * 294 / scene.W >= 44          # the browser test checks the frame really is that wide at 320 px


def test_objects_stand_on_something_stay_in_the_room_and_do_not_hide_each_other():
    for rm in rooms.ALL:
        last, now = scene.frames(rm)
        declared = {c["id"] for c in rm["changes"]}
        assert all(scene.supported(o, last) for o in last), rm["id"]
        assert all(scene.supported(o, now) for o in now if o["id"] not in declared), rm["id"]
        for frame in (last, now):
            for o in frame:
                assert o["x"] >= -0.5 and o["y"] >= 0 and o["x"] + o["w"] <= scene.W + 0.5 and o["y"] + o["h"] <= scene.H, (rm["id"], o["id"])
            for p, q in itertools.combinations(frame, 2):
                if LAYER[p["row"]] == LAYER[q["row"]]:
                    assert scene.overlap(box(p), box(q)) <= 0.05 * min(p["w"] * p["h"], q["w"] * q["h"]), (rm["id"], p["id"], q["id"])


def test_no_anomaly_is_covered_up_by_something_drawn_over_it():
    for rm in rooms.ALL:
        last, now = scene.frames(rm)
        declared = {c["id"] for c in rm["changes"]}
        for frame in (last, now):
            order = scene.paint_order(frame)
            for i, obj in enumerate(order):
                if obj["id"] in declared:
                    covered = sum(scene.overlap(box(obj), box(above)) for above in order[i + 1:])
                    assert covered <= 0.5 * obj["w"] * obj["h"], (rm["id"], obj["id"])


def _luminance(colour):
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def test_the_outline_stands_out_against_every_wall_and_floor():
    ink = _luminance(draw.INK)
    for wall, ground, _trim in scene.PALETTES.values():
        for back in (wall, ground):
            assert (ink + 0.05) / (_luminance(back) + 0.05) >= 7


def test_the_list_view_tells_every_anomaly_apart_in_words():
    for rm in rooms.ALL:
        last, now = scene.frames(rm)
        a = {o["id"]: scene.describe(o, last) for o in last}
        b = {o["id"]: scene.describe(o, now) for o in now}
        for change in rm["changes"]:
            assert a.get(change["id"]) != b.get(change["id"]), (rm["id"], change["id"])
        for oid in set(a) & set(b) - {c["id"] for c in rm["changes"]}:
            assert a[oid] == b[oid], (rm["id"], oid)


def test_every_variant_used_has_its_own_words():
    for rm in rooms.ALL:
        for frame in scene.frames(rm):
            for o in frame:
                assert o["shape"] in scene.DRAWINGS
                assert words.variant_words(o["shape"], o["variant"]) or (o["shape"], o["variant"]) not in words.VARIANTS and o["variant"] is None, (
                    rm["id"], o["shape"], o["variant"])


def test_every_field_note_is_its_own():
    notes = [a["note"] for a in rooms.everything()]
    assert len(set(notes)) == len(notes) and all(notes)


def test_it_is_fixed_no_clock_no_chance():
    for path in list(GAME_DIR.glob("*.py")) + list((GAME_DIR / "tools").glob("*.py")):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from) (random|time|datetime)\b", text, re.M), path.name
    one = [json.dumps(scene.room_svg(r, scene.frames(r)[1])) for r in rooms.ALL]
    assert one == [json.dumps(scene.room_svg(r, scene.frames(r)[1])) for r in rooms.ALL]
