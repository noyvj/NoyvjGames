"""GI-4 in the real page: choosing an Atlas region and opening the level select."""

from browser_helpers import open_game
from playwright.sync_api import sync_playwright


def test_an_atlas_region_can_be_chosen(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("window.NoyvjLevelStart('coastal_port')")
        page.wait_for_function("document.querySelector('#atlas-status').textContent.startsWith('Coastal Port:')")
        assert "300" in page.inner_text("#funds-display")
        page.evaluate("document.querySelectorAll('.tutorial-overlay, #tutorial-overlay').forEach(e => e.remove())")
        page.click("#atlas-open-button", force=True)
        assert page.is_visible("#level-select")
        assert "Mountain Valley" in page.inner_text("#level-select")
        assert page.page_errors == []
        browser.close()
