"""A working example of a browser test: pass a job with the mouse and the keys, save locally, reload and find it again.
Copy this file for a new one (see browser_helpers.py)."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_fit_run_reload_and_it_is_still_passed(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#slots [data-fit]")
            for _ in range(3):
                page.get_by_test_id("loadout-lab-hint").click()
            page.click("#build-button")
            code = page.evaluate("window.LoadoutLabApp.view.challenge.code")
            page.click("#clear-button")
            page.locator('[data-fit="0-%s"]' % code[0]).click()          # the mouse for the Core
            for digit in code[1:]:
                page.keyboard.press(str(int(digit) + 1))                  # the keys for the rest; each fit chooses the next slot
            assert page.evaluate("window.LoadoutLabApp.view.challenge.code") == code
            page.keyboard.press("r")
            assert page.get_by_test_id("loadout-lab-status").inner_text().startswith("Pass!")
            assert page.locator("#stat-passed").inner_text() == "1/40"
            page.click("#book-toggle-button")
            assert "found 1 of" in page.inner_text("#book-pages")
            page.reload()
            page.wait_for_function("document.querySelector('#stat-passed').textContent === '1/40'", timeout=90000)
            assert page.page_errors == []
        finally:
            browser.close()
