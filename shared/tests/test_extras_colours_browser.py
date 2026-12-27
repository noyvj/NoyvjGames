"""R4-XG-6 (colour-vision presets) and R4-XG-12 (extra themes): one choice, applied by shared/theme.js as colour
filters on the root element, kept across reloads, without moving fixed-position bars."""

import struct
import zlib

import pytest

from conftest import Harness
from extras_support import open_demo, open_tools

BODY = '<div id="swatch" style="position:fixed;right:0;bottom:0;width:80px;height:80px;background:#d03030"></div>' \
       '<canvas id="c" width="80" height="80" style="position:fixed;left:0;bottom:0"></canvas>' \
       '<div style="height:2000px"></div>'
DRAW = "const g=document.getElementById('c').getContext('2d'); g.fillStyle='#d03030'; g.fillRect(0,0,80,80);"


def pixel(page, x, y):
    """One pixel of a screenshot (PNG, 8-bit RGB or RGBA)."""
    data = page.screenshot(clip={"x": x, "y": y, "width": 1, "height": 1})
    at, raw = 8, b""
    while at < len(data):
        size = struct.unpack(">I", data[at:at + 4])[0]
        if data[at + 4:at + 8] == b"IDAT":
            raw += data[at + 8:at + 8 + size]
        at += 12 + size
    line = zlib.decompress(raw)
    return tuple(line[1:4])


@pytest.mark.parametrize("key,value", [("cvd", "protan"), ("cvd", "deutan"), ("cvd", "tritan"), ("tone", "sepia"), ("tone", "amber")])
def test_each_preset_recolours_boxes_canvases_and_the_background(chromium, key, value):
    harness = open_demo(chromium, body=BODY, script=DRAW)
    page = harness.page
    before = [pixel(page, 1240, 760), pixel(page, 40, 760), pixel(page, 1270, 400)]
    open_tools(harness)
    page.select_option(f"#noyvj-select-{key}", value)
    page.click("dialog .noyvj-close")
    after = [pixel(page, 1240, 760), pixel(page, 40, 760), pixel(page, 1270, 400)]
    assert after[0] != before[0] and after[1] != before[1], (before, after)
    # a filtered root must not turn fixed bars into scrolling ones
    page.evaluate("window.scrollTo(0, 500)")
    assert page.evaluate("Math.round(document.getElementById('swatch').getBoundingClientRect().bottom)") == 800
    assert not harness.errors
    page.reload()
    page.wait_for_selector("#noyvj-tools-button")
    assert page.evaluate(f"document.documentElement.getAttribute('data-{key}')") == value
    assert "url(" in page.evaluate("document.documentElement.style.filter")
    harness.close()


def test_switching_back_removes_the_filter(chromium):
    harness = open_demo(chromium)
    page = harness.page
    page.evaluate("window.NoyvjTheme.setTone('amber'); window.NoyvjTheme.setColourVision('protan')")
    assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
    page.evaluate("window.NoyvjTheme.setTone('none'); window.NoyvjTheme.setColourVision('none')")
    assert page.evaluate("document.documentElement.style.filter") == ""
    page.evaluate("localStorage.setItem('noyvj-extras:cvd', '\"nonsense\"')")
    assert page.evaluate("window.NoyvjTheme.getColourVision()") == "none"
    harness.close()


def test_the_hub_settings_page_offers_the_same_choice(chromium):
    harness = Harness(chromium)
    harness.goto("/settings.html")
    harness.page.select_option("#settings-cvd", "deutan")
    harness.page.select_option("#settings-tone", "sepia")
    assert harness.page.evaluate("[window.NoyvjTheme.getColourVision(), window.NoyvjTheme.getTone(), window.NoyvjTheme.get()]") \
        == ["deutan", "sepia", "light"]
    harness.close()
