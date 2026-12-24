"""The drawings are built in code: every tray shows exactly its number (single buns up to eight, then boxes of eight) and is well-formed SVG."""

from xml.dom import minidom

import orders
import render


def test_each_tray_draws_its_own_number():
    for size in {t for o in orders.ALL for row in o["rows"] for t in row["trays"]} | {16, 32, 64, 128}:
        kind, count = render.stack(size)
        assert count * (8 if kind == "box" else 1) == size
        for on in (True, False):
            svg = render.tray_svg(size, on)
            doc = minidom.parseString(svg)
            assert doc.documentElement.tagName == "svg" and doc.documentElement.getAttribute("aria-hidden") == "true"
        lit = render.tray_svg(size, True)
        assert lit.count('class="bk-%s"' % kind) == count, size


def test_the_counter_banner_is_well_formed_and_named():
    for done in (True, False):
        doc = minidom.parseString(render.counter_svg(done, "The counter"))
        assert doc.documentElement.getAttribute("aria-label") == "The counter"
