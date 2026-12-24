"""The achievement panel, the unlock message and the next-up chip in a real page."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_serving_the_first_slip_says_so_and_fills_the_panel(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#rows .switch")
            assert page.locator("#achievements-toggle-button").inner_text() == "Achievements (0/14)"
            page.get_by_role("button", name="2 tray, Off").click()
            page.get_by_test_id("binary-bakery-ring").click()
            assert "Achievement unlocked: First Bell." in page.locator("#toast").inner_text()
            page.locator("#achievements-toggle-button").click()
            assert page.locator("#achievements-list li.earned").count() == 1
            assert page.locator('[data-achievement-id="ten_slips"] .tick').inner_text() == "1/10"
            page.reload()
            page.wait_for_function("document.querySelector('#achievements-toggle-button').textContent === 'Achievements (1/14)'", timeout=90000)
            assert "unlocked" not in page.locator("#toast").inner_text(), "loading a save never announces old achievements"
            assert page.page_errors == []
        finally:
            browser.close()
