"""The real page in headless Chromium: it loads, a move breaks the first room, and it stays usable on a narrow screen.
Copy this file for a new browser test."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


@pytest.mark.parametrize("width", [320, 1280])
def test_the_page_loads_logs_a_glitch_and_does_not_scroll_sideways(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 800)
        try:
            page.wait_for_selector("#board svg")
            page.locator("#room-panel").focus()
            for key in ("ArrowRight", "ArrowRight", "g", "ArrowDown", "ArrowRight", "ArrowDown"):
                page.keyboard.press(key)
            assert page.locator("#stamp").is_visible()
            assert page.locator("#stat-found").inner_text() == "1/56"
            page.wait_for_timeout(500)                     # the stamp's slam is over
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            assert page.page_errors == []
        finally:
            browser.close()
