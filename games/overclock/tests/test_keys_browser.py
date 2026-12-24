"""Keyboard play, the About panel, the tutorial and the opening screen in the real page."""

from browser_helpers import READY, open_game
from playwright.sync_api import sync_playwright


def test_a_fight_from_the_keyboard(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.click('[data-sector="s01"]')
            page.keyboard.press("e")
            assert page.is_visible("#fire-button")
            page.keyboard.press("1")
            page.keyboard.press("ArrowRight")
            assert page.evaluate("document.activeElement.dataset.slot") == "1"
            page.keyboard.press("s")
            assert page.get_attribute('#ring [data-slot="1"]', "data-module") == "laser"
            assert "1 of 2" in page.inner_text("#ring-help")
            page.keyboard.press("u")
            assert "2 of 2" in page.inner_text("#ring-help")
            page.keyboard.press("o")
            assert page.get_attribute("#overclock-button", "aria-pressed") == "true"
            page.keyboard.press("h")
            assert page.is_visible("#hint-text")
            page.keyboard.press("f")
            assert page.inner_text("#enemy-num") == "12/22"
            page.keyboard.press("?")
            assert "S: swap" in page.inner_text("body")
            page.keyboard.press("f")                                    # the help card is open: keys wait
            assert page.inner_text("#enemy-num") == "12/22"
            page.keyboard.press("Escape")
            assert page.page_errors == []
        finally:
            browser.close()


def test_opening_screen_tutorial_and_about(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.goto(base + "index.html")
            page.reload()
            page.wait_for_selector("#opening-screen", timeout=90000)
            page.get_by_role("button", name="New Game").click()
            page.get_by_role("button", name="Show me how it works").click()
            page.wait_for_selector("#tutorial-card", timeout=90000)
            page.wait_for_function(READY, timeout=90000)
            seen = 0
            while page.query_selector("#tutorial-card") and page.is_visible("#tutorial-card") and seen < 20:
                page.click("#tutorial-card .tutorial-next-button")
                seen += 1
            assert seen == 11
            page.click("#info-page-toggle-button")
            assert "No deck, no dice" in page.inner_text("#info-page-panel")
            assert page.page_errors == []
        finally:
            browser.close()
