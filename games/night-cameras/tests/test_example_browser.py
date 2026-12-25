"""A working example of a browser test: close a case with the mouse and the keys, save locally, reload and find it again.
Copy this file for a new one (see browser_helpers.py)."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_close_a_case_reload_and_it_is_still_closed(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.get_by_test_id("night-cameras-camera-5").click()
            page.keyboard.press("ArrowRight")
            assert "01:00" in page.get_by_test_id("night-cameras-words").inner_text()
            for _ in range(3):
                page.get_by_test_id("night-cameras-hint").click()
            page.locator("#fill-button").click()
            page.get_by_test_id("night-cameras-answer").click()
            assert page.locator("#result-card").is_visible()
            assert page.locator("#stat-closed").inner_text() == "1/36"
            page.reload()
            page.wait_for_function("document.querySelector('#stat-closed').textContent === '1/36'", timeout=90000)
            assert page.page_errors == []
        finally:
            browser.close()
