"""R4-PD-1: the service book in the real page, by keyboard, at phone and desktop widths."""

import pytest
from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


@pytest.mark.parametrize("width", [320, 1280])
def test_a_built_service_fills_its_page_and_the_book_fits(base, width):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, 800)
        page.wait_for_function("document.querySelector('#collection-toggle-button')")
        page.evaluate("document.getElementById('housing-invest-button').click()")
        page.evaluate("document.getElementById('advance-round-button').click()")
        page.focus("#collection-toggle-button")
        page.keyboard.press("Enter")
        page.wait_for_selector("#service-book", state="visible")
        assert "Service book (1/8 pages)" in page.inner_text("#collection-panel")
        box = page.evaluate("(() => { const e = document.getElementById('service-book');"
                            " return [e.scrollWidth, e.clientWidth]; })()")
        assert box[0] <= box[1] + 1, box
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        assert not page.page_errors
        browser.close()
