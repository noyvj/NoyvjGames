"""THE EXAMPLE of a browser test for this game: copy this shape for a new one (tests/browser_helpers.py explains it)."""

from browser_helpers import open_game
from playwright.sync_api import sync_playwright


def test_the_game_opens_and_building_a_tower_spends_gold(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.click('[data-testid="last-line-chip-A"]')
            page.click('[data-testid="last-line-build-thorn"]')
            assert page.inner_text("#stat-gold") == "100"
            assert page.page_errors == []
        finally:
            browser.close()
