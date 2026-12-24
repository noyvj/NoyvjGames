"""The real page in headless Chromium: it loads and stays usable on a narrow screen. Copy this file for a new browser test."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


@pytest.mark.parametrize("width", [320, 1280])
def test_the_page_loads_and_does_not_scroll_sideways(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 800)
        try:
            assert page.locator("#station-panel").is_visible()
            assert page.locator("#stat-lit").inner_text().startswith("0")
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            assert page.page_errors == []
        finally:
            browser.close()
