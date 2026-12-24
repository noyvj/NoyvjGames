"""The real page in headless Chromium: it loads, opens the Field Catalogue and stays usable on a narrow screen.
Copy this file for a new browser test."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


@pytest.mark.parametrize("width", [320, 1280])
def test_the_page_loads_opens_the_catalogue_and_does_not_scroll_sideways(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 800)
        try:
            page.locator("#catalogue-toggle-button").click()
            assert page.locator("#catalogue-panel").is_visible()
            page.wait_for_selector("#catalogue-groups details")
            assert page.locator("#catalogue-summary").inner_text().strip()
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            frame = page.locator('#frames .frame[data-frame="now"]').bounding_box()
            assert frame["width"] * 54 / 360 >= 43.5          # a tap box is about 44 screen pixels even on the narrowest phone
            assert page.page_errors == []
        finally:
            browser.close()
