"""GI-12 in the real page: join the week, see its fixed events, play a round."""

from browser_helpers import open_game
from playwright.sync_api import sync_playwright


def test_the_region_of_the_week_boots_and_plays(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("document.querySelectorAll('.tutorial-overlay, #tutorial-overlay').forEach(e => e.remove())")
        page.click("#region-week-button", force=True)
        page.wait_for_function("document.querySelector('#atlas-status').textContent.includes('Fixed events')")
        assert page.text_content("#region-week-button") == "Leave Region of the Week"
        page.click("#advance-round-button", force=True)
        page.wait_for_function("document.querySelector('#round-display').textContent.includes('2')")
        assert page.is_hidden("#region-week-button")
        assert page.page_errors == []
        browser.close()
