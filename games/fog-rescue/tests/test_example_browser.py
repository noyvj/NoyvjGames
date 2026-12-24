"""A working example of a browser test: light a wood's route with the mouse and the keys, save locally, reload and find it again.
Copy this file for a new one (see browser_helpers.py)."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_lead_the_fawn_home_reload_and_it_is_still_home(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#board-lamps .lamp")
            for _ in range(3):
                page.get_by_test_id("fog-rescue-hint").click()
            route = page.evaluate("window.FogRescueApp.view.wood.hint.route")
            page.get_by_test_id("fog-rescue-lamp-%d" % (route[0] + 1)).click()
            for n in route[1:]:
                page.keyboard.press(str(n + 1))
            assert page.locator("#home-card").is_visible()
            assert page.locator("#stat-cleared").inner_text() == "1/40"
            page.reload()
            page.wait_for_function("document.querySelector('#stat-cleared').textContent === '1/40'", timeout=90000)
            assert page.page_errors == []
        finally:
            browser.close()
