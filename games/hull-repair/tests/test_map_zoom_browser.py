"""R4-HRPC-1: the station cutaway zooms and pans, pointing reads a room, a click opens it, and keys and buttons do the same."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

VIEWBOX = "document.querySelector('#map-holder svg').getAttribute('viewBox')"


def _open_station(page):
    page.evaluate("document.getElementById('rooms-toggle-button').click()")   # the Desktop layout shows it as an icon
    page.wait_for_selector("#map-holder svg", state="visible")


def test_desktop_wheel_zoom_drag_pan_hover_and_click(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.goto(base + "pc.html#play")
        page.wait_for_function("document.getElementById('engine-status').textContent === ''", timeout=90000)
        _open_station(page)
        full = page.evaluate(VIEWBOX)
        frame = page.locator(".pc-window-frame:has(#rooms-panel)").bounding_box()
        assert frame["width"] > 1000
        room = page.locator('#map-holder .hr-room[data-id="airlock-two"]')
        room.hover()
        assert page.inner_text("#map-readout").startswith("Airlock Two:")
        box = page.locator("#map-holder").bounding_box()
        cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.move(cx, cy)
        page.mouse.wheel(0, -300)
        page.wait_for_function(VIEWBOX + " !== %r" % full)
        zoomed = page.evaluate(VIEWBOX)
        page.mouse.down()
        page.mouse.move(cx + 60, cy + 30, steps=6)
        page.mouse.up()
        assert page.evaluate(VIEWBOX) != zoomed
        assert page.is_visible("#map-holder"), "the click that ends a pan must not open a room"
        page.click("#map-fit-button")
        assert page.evaluate(VIEWBOX) == full
        second = page.locator("#map-holder .hr-room[data-id]").nth(2)
        wanted = second.get_attribute("data-id")
        second.click()
        page.wait_for_selector("#rooms-panel", state="hidden")
        assert wanted and page.page_errors == []
        browser.close()


def test_buttons_and_keys_zoom_on_a_phone_and_nothing_overflows(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        page.click("#rooms-toggle-button")
        page.click("#map-show-button")                     # on a phone the deck list comes first (R4-HRMO-4)
        page.wait_for_selector("#map-zoom-in-button", state="visible")
        full = page.evaluate(VIEWBOX)
        page.click("#map-zoom-in-button")
        assert page.evaluate(VIEWBOX) != full
        page.focus("#map-zoom-in-button")
        page.keyboard.press("0")
        assert page.evaluate(VIEWBOX) == full
        page.keyboard.press("+")
        assert page.evaluate(VIEWBOX) != full
        page.click("#map-fit-button")
        assert page.evaluate(VIEWBOX) == full
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()
