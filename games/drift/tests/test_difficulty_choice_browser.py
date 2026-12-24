"""AN-17: Easy shows the tip, Hard hides the two planning boxes."""


def test_the_levels_change_only_the_help(base):
    from playwright.sync_api import sync_playwright

    from browser_helpers import open_game

    with sync_playwright() as p:
        browser, page = open_game(p, base)
        boxes = page.locator("details:has(> #forecast-display), details:has(> #roi-display)")
        page.evaluate("NoyvjDifficulty.set('drift', 'easy')")
        assert page.locator("#easy-tip").is_visible()
        page.evaluate("NoyvjDifficulty.set('drift', 'hard')")
        assert page.locator("#easy-tip").is_hidden()
        assert [boxes.nth(i).is_visible() for i in range(boxes.count())] == [False, False]
        page.evaluate("NoyvjDifficulty.set('drift', 'normal')")
        assert boxes.first.is_visible()
        assert not page.page_errors
        browser.close()
