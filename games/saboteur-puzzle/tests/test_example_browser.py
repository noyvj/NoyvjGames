"""The real page in headless Chromium: it loads, a case can be closed, and it stays usable on a narrow screen. Copy this file for a new browser test."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


@pytest.mark.parametrize("width", [320, 1280])
def test_the_page_loads_closes_a_case_and_does_not_scroll_sideways(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 800)
        try:
            page.select_option("#name-select-0", "0")          # Fenna, the answer to the first case
            page.click("#name-button")
            assert page.locator("#result-card").is_visible()
            assert page.locator("#stat-cleared").inner_text() == "1/40"
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            assert page.page_errors == []
        finally:
            browser.close()
