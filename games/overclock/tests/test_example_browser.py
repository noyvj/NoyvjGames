"""The browser test to copy: open the real page, click, and read what the player sees."""

from browser_helpers import open_game
from playwright.sync_api import sync_playwright


def test_a_turn_is_played_and_survives_a_reload(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.click('[data-sector="s01"]')
            page.click("#engage-button")
            assert "If you fire: Hits 5" in page.inner_text("#forecast")
            page.click("#overclock-button")
            assert "Hits 10" in page.inner_text("#forecast")
            page.click("#fire-button")
            assert page.inner_text("#enemy-num") == "12/22"
            assert "Laser fires twice." in page.inner_text("#log-list")
            page.reload()
            page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
            assert page.inner_text("#enemy-num") == "12/22"
            assert page.page_errors == []
        finally:
            browser.close()
