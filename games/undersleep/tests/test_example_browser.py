"""The real page in headless Chromium: it loads, a day can be run, and it stays usable on a narrow screen. Copy this file for a new browser test."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


@pytest.mark.parametrize("width", [320, 1280])
def test_the_page_runs_a_day_and_does_not_scroll_sideways(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 800)
        try:
            page.click("#run-button")
            if page.locator("#pending-card").is_visible():
                page.click("#pending-choices button >> nth=0")
            assert page.locator("#debrief-card").is_visible()
            page.click("#debrief-close")
            assert "Day 2" in page.locator("#day-label").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            assert page.page_errors == []
        finally:
            browser.close()
