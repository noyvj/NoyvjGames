"""R4-RSMO-7: a phone on its side puts the room on the left and the list on the right."""

import pytest
from browser_helpers import open_game


@pytest.mark.parametrize("width,height", [(568, 320), (844, 390)])
def test_landscape_is_a_workbench(base, width, height):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        try:
            page.locator("#room-panel").evaluate("e => e.scrollIntoView()")
            room = page.locator("#room-panel").bounding_box()
            editor = page.locator("#editor-panel").bounding_box()
            assert room["x"] + room["width"] <= editor["x"] + 1
            assert abs(room["y"] - editor["y"]) < 4
            run = page.locator("#run-button").bounding_box()
            assert run["y"] + run["height"] <= height                # Run is in view beside the list
            assert page.evaluate("getComputedStyle(document.querySelector('#palette')).position") == "static"
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            assert not page.query_selector("#split-bar")
            assert page.page_errors == []
        finally:
            browser.close()
