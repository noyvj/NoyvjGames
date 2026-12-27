"""The number key from its unset state, and a board holding a Python None surviving a reload."""

import pytest
from browser_helpers import open_game


def test_one_lower_from_nothing_set_is_25_and_a_shift_reading_survives_a_reload(base):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#board button")
            skip = page.get_by_test_id("tutorial-skip")
            if skip.count() and skip.is_visible():
                skip.click()
            number = page.locator("#board .dial-value")
            assert number.inner_text() == "Number: 0"
            page.locator('#board [data-key="minus"]').click()
            assert number.inner_text() == "Number: 25"
            page.locator('#board [data-key="read"]').click()
            reading = page.locator("#board .reading-text").inner_text()
            page.reload()
            page.wait_for_selector("#board .reading-text", timeout=90000)
            assert page.locator("#board .reading-text").inner_text() == reading
            assert number.inner_text() == "Number: 25"
            assert page.page_errors == []
        finally:
            browser.close()
