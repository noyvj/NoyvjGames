"""The real page in headless Chromium: it loads, a module can be opened, and it stays usable on a narrow screen. Copy this file for a new browser test."""

import pytest
from browser_helpers import open_game

import jobs

playwright = pytest.importorskip("playwright.sync_api")


@pytest.mark.parametrize("width", [320, 1280])
def test_the_page_loads_opens_a_module_and_does_not_scroll_sideways(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 800)
        try:
            answer = jobs.modules("c1j1")[0]["answer"]              # a Tie Lines module: the answer is a line number
            page.click('#entry [data-value="%s"]' % answer)
            assert page.locator("#opened-card").is_visible()
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            assert page.page_errors == []
        finally:
            browser.close()
