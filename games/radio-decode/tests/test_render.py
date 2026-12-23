"""The drawings and the bench view are well-formed and say in words what they show."""

import re
import xml.dom.minidom

import bench_view
import messages
import render
from helpers import fresh, h


def test_every_drawing_is_well_formed_svg_and_repeatable():
    for svg in (render.scope_svg(10, 8, "Scope"), render.scope_svg(18, 0, "Scope"), render.dial_svg(0), render.dial_svg(200), render.wheel_svg(3)):
        xml.dom.minidom.parseString(svg)
    assert render.scope_svg(10, 8, "x") == render.scope_svg(10, 8, "x") != render.scope_svg(10, 0, "x")
    assert 'aria-label="Shift wheel at 3: the signal letter A reads as X"' in render.wheel_svg(3)


def test_the_tiles_keep_the_shape_of_the_message():
    msg = messages.BY_ID["n02"]
    words = bench_view.words(msg, "_" * len(msg["plain"]))
    assert len(words) == len(msg["plain"].split())
    fixed = [t["read"] for w in words for t in w if t["fixed"]]
    assert fixed == re.findall(r"[^A-Za-z ]", msg["plain"].upper())


def test_the_helper_shows_the_sum_and_never_the_letter():
    assert bench_view.symbol_help("bits", "01001000") == "01001000 is 64 + 8 = 72"
    assert bench_view.symbol_help("hex", "4F") == "4F is 4 x 16 + 15 = 79"
    assert bench_view.symbol_help("morse", ".-") == ".- is dot dash"
    table = bench_view.table("bits")
    assert table[0] == {"letter": "A", "code": "01000001", "value": "65"} and len(table) == 26


def test_the_bench_view_carries_what_the_page_draws():
    fresh()
    b = h("jump", id="n03")["bench"]
    assert b["kind"] == "hex" and b["words"] and not b["reading"] and b["output"] == "" and b["note"]
    assert [c["id"] for c in b["choices"] if c["first"]][0] == "bits"
