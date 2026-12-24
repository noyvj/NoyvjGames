"""AN-17: Hard drives the game's own hard mode; Easy writes the preview out."""


def test_the_levels_drive_hard_mode_and_the_preview(base):
    from playwright.sync_api import sync_playwright

    from browser_helpers import open_game

    with sync_playwright() as p:
        browser, page = open_game(p, base)
        button = page.locator("#hard-mode-toggle-button")
        page.evaluate("NoyvjDifficulty.set('thaw', 'hard')")
        assert button.text_content() == "Hard mode: on"
        page.evaluate("NoyvjDifficulty.set('thaw', 'easy')")
        assert button.text_content() == "Hard mode: off"
        assert page.locator("#easy-preview").text_content().startswith("Next round preview")
        page.evaluate("NoyvjDifficulty.set('thaw', 'normal')")
        assert page.locator("#easy-preview").text_content() == ""
        assert not page.page_errors
        browser.close()
