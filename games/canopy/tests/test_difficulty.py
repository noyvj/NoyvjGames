"""AN-17: Easy turns the Coach hints on; Hard is the existing Forest ranger setting, never replacing a played forest unasked."""

from playwright.sync_api import sync_playwright

from browser_helpers import open_game


def test_the_levels_drive_the_coach_and_the_ranger_setting(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_selector("#difficulty-slot .noyvj-diff")
        select = "document.getElementById('difficulty-select').value"
        coach = "document.getElementById('coach-hints-checkbox').checked"
        page.evaluate("NoyvjDifficulty.set('canopy', 'easy')")
        assert page.evaluate(coach) and page.evaluate(select) == "normal"
        page.evaluate("NoyvjDifficulty.set('canopy', 'hard')")
        assert not page.evaluate(coach) and page.evaluate(select) == "ranger"
        page.evaluate("NoyvjDifficulty.set('canopy', 'normal')")
        assert page.evaluate(select) == "normal"
        # a played forest is asked about first, and nothing changes until the answer
        page.click("#plot-grid > :first-child")
        page.click("#clear-button")
        assert page.evaluate("NoyvjDifficulty.set('canopy', 'hard')") is False
        assert page.evaluate(select) == "normal"
        page.click("#confirm-dialog-confirm")
        assert page.evaluate(select) == "ranger" and page.evaluate("NoyvjDifficulty.get('canopy')") == "hard"
        assert page.page_errors == []
        browser.close()
