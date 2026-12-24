"""AN-17: the difficulty choice is page-only (a method tip on Easy, hidden odds on Hard)."""

from playwright.sync_api import sync_playwright

from browser_helpers import base, open_game  # noqa: F401


def test_easy_shows_a_tip_and_hard_hides_the_odds(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        assert page.locator("#method-tip").is_hidden() and page.evaluate("HC.showOdds()")
        page.evaluate("NoyvjDifficulty.set('heist-committee', 'easy')")
        assert page.locator("#method-tip").is_visible()
        page.evaluate("NoyvjDifficulty.set('heist-committee', 'hard')")
        assert page.locator("#method-tip").is_hidden() and not page.evaluate("HC.showOdds()")
        assert not page.page_errors
        browser.close()
