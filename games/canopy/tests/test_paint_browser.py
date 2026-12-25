"""R4-CA-6: dragging with the mouse paints a row; Esc turns the tool off."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_drag_paints_several_plots(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 900)
        page.wait_for_selector("#paint-bar")
        page.click("#paint-clear")
        page.locator("#plot-0").scroll_into_view_if_needed()
        first, third = page.locator("#plot-0").bounding_box(), page.locator("#plot-2").bounding_box()
        page.mouse.move(first["x"] + 10, first["y"] + 10)
        page.mouse.down()
        page.mouse.move(third["x"] + 10, third["y"] + 10, steps=12)
        page.mouse.up()
        page.wait_for_selector("#plot-2.plot-bare")
        assert page.locator("#plot-grid .plot-bare").count() == 3
        page.keyboard.press("Escape")
        assert page.get_attribute("#paint-off", "aria-pressed") == "true"
        assert page.page_errors == []
        browser.close()
