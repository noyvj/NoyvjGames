"""GI-8 in the real page: open the planner, place a homes block and a school beside it."""

from browser_helpers import open_game
from playwright.sync_api import sync_playwright


def test_the_planner_plays_in_the_page(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("document.querySelectorAll('.tutorial-overlay, #tutorial-overlay').forEach(e => e.remove())")
        page.click("#district-toggle-button", force=True)
        page.click("[data-act='district:cell:0,0']", force=True)
        page.click("[data-act='district:pick:school']", force=True)
        page.click("[data-act='district:cell:1,0']", force=True)
        page.wait_for_function("document.querySelector('#district-body').textContent.includes('District score 16')")
        assert page.evaluate("document.activeElement.getAttribute('data-act')") == "district:cell:1,0"
        assert page.page_errors == []
        browser.close()
