"""The Desktop page's extras: keys, undo, the strip, the gauge, hover cards, the wheel, dragging, the log and the catalogue."""

from browser_helpers import open_game
from playwright.sync_api import sync_playwright


def open_desk(p, base):
    browser, page = open_game(p, base)
    page.goto(base + "pc.html#play")
    page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
    return browser, page


def engage(page):
    page.click('[data-sector="s01"]')
    page.click("#engage-button")
    page.evaluate("document.activeElement.blur()")


def test_a_turn_from_the_keyboard(base):
    with sync_playwright() as p:
        browser, page = open_desk(p, base)
        try:
            engage(page)
            page.keyboard.press("ArrowRight")
            assert page.evaluate("document.activeElement.dataset.slot") == "0"
            page.keyboard.press("Enter")
            assert page.get_attribute('#ring [data-slot="1"]', "data-module") == "laser"
            assert "1 of 2" in page.inner_text("#ring-help")
            page.keyboard.press("o")
            page.keyboard.press("Space")
            assert "Turns 1" in page.inner_text("#status-line")
            assert "Shield fires twice." in page.inner_text("#log-list")
            assert page.page_errors == []
        finally:
            browser.close()
