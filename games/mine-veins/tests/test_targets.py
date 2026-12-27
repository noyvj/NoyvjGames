"""The line totals are buttons, so the row totals are full-width targets; a narrow Desktop page does not shrink the face to fit its height."""

import pytest
from browser_helpers import open_game


@pytest.mark.parametrize("file", ["index.html", "pc.html"])
def test_totals_and_squares_are_big_enough_on_a_phone(base, file):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        try:
            page.goto(base + file + "#play")
            page.wait_for_selector("#board button", timeout=90000)
            skip = page.get_by_test_id("tutorial-skip")
            if skip.count() and skip.is_visible():
                skip.click()
            page.locator("#level-chapters [data-level]").last.click()
            for total in page.locator("#board .row-totals button.total").all():
                assert total.bounding_box()["width"] >= 43.5   # a column total can only be as wide as its column
            cell = page.locator("#board button.cell").first.bounding_box()
            assert cell["width"] >= 34, cell
            assert page.evaluate("document.documentElement.scrollWidth") <= 360
            assert page.page_errors == []
        finally:
            browser.close()
