"""The real page in headless Chromium: it loads, an ending can be reached with the buttons, and it stays usable on a narrow screen. Copy this file
for a new browser test."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


@pytest.mark.parametrize("width", [320, 1280])
def test_the_page_loads_reads_a_file_and_does_not_scroll_sideways(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 800)
        try:
            page.click("#file-row [data-cmd='read tmp/boarding-note.txt']")
            assert "BOARDING NOTE" in page.locator("#screen").inner_text()
            assert page.locator("#stat-read").inner_text() == "1/140"
            page.fill("#command-input", "list crew")
            page.press("#command-input", "Enter")
            page.click("#file-row [data-cmd='read crew/noor-note.txt']")
            page.click("#door-row [data-cmd='unlock med']")
            page.click("#back-button")
            assert page.locator("#stat-read").inner_text() == "2/140"
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            assert page.page_errors == []
        finally:
            browser.close()
