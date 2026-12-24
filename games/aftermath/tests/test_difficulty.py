"""AN-17: Easy and Hard tick two options the game already has (the mentor, the fog of war); Normal unticks them again."""

from playwright.sync_api import sync_playwright

from browser_helpers import base, open_game  # noqa: F401


def test_the_levels_drive_the_mentor_and_the_fog(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_selector("#fog-toggle", state="attached")
        mentor, fog = page.locator("#mentor-toggle"), page.locator("#fog-toggle")
        assert not mentor.is_checked() and not fog.is_checked()
        page.evaluate("NoyvjDifficulty.set('aftermath', 'easy')")
        assert mentor.is_checked() and not fog.is_checked()
        page.evaluate("NoyvjDifficulty.set('aftermath', 'hard')")
        assert fog.is_checked() and not mentor.is_checked()
        assert page.locator("#fog-blurb").text_content().startswith("On:")
        page.evaluate("NoyvjDifficulty.set('aftermath', 'normal')")
        assert not fog.is_checked() and not mentor.is_checked()
        assert page.errors == []
        browser.close()
