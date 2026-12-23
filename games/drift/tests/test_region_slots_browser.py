"""I-6 in the real page: switch to a second region and back."""

from browser_helpers import open_game
from playwright.sync_api import sync_playwright


def test_switching_slots_in_the_page(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("document.querySelectorAll('.tutorial-overlay, #tutorial-overlay').forEach(e => e.remove())")
        page.click("#services-invest-button", force=True)
        page.click("#advance-round-button", force=True)
        page.wait_for_function("document.querySelector('#round-display').textContent.includes('2')")
        assert page.locator("#slot-bar button").count() == 3
        page.click("#slot-bar [data-act='slot:1']", force=True)
        page.wait_for_function("document.querySelector('#round-display').textContent.includes('1')")
        page.click("#slot-bar [data-act='slot:0']", force=True)
        page.wait_for_function("document.querySelector('#round-display').textContent.includes('2')")
        assert page.page_errors == []
        browser.close()
