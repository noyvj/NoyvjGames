"""AN-17: the difficulty choice is page-only (a method tip and arrows on Easy, no arrows on Hard)."""

from playwright.sync_api import sync_playwright

from browser_helpers import base, open_game  # noqa: F401


def test_easy_shows_a_tip_and_hard_locks_the_arrows_off(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        box = page.locator("#hints-checkbox")
        assert page.locator("#method-tip").is_hidden() and box.is_enabled() and box.is_checked()
        page.evaluate("NoyvjDifficulty.set('chronicle', 'easy')")
        assert page.locator("#method-tip").is_visible() and box.is_disabled() and box.is_checked()
        page.evaluate("NoyvjDifficulty.set('chronicle', 'hard')")
        assert page.locator("#method-tip").is_hidden() and box.is_disabled() and not box.is_checked()
        page.evaluate("NoyvjDifficulty.set('chronicle', 'normal')")
        assert box.is_enabled() and box.is_checked()   # the saved setting was never changed
        assert not page.page_errors
        browser.close()
