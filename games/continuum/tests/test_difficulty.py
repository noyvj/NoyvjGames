"""AN-17: Hard is the existing Hard Mode switch, Easy shows a method tip; both ways of switching agree."""

from playwright.sync_api import sync_playwright

from browser_helpers import open_game


def test_the_choice_and_the_hard_mode_switch_stay_in_step(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_selector("#difficulty-slot .noyvj-diff", state="attached")
        on = "document.getElementById('hard-mode-toggle-button').classList.contains('active')"
        assert not page.evaluate(on) and page.locator("#method-tip").is_hidden()
        page.evaluate("NoyvjDifficulty.set('continuum', 'hard')")
        assert page.evaluate(on)
        page.evaluate("NoyvjDifficulty.set('continuum', 'easy')")
        assert not page.evaluate(on) and page.locator("#method-tip").is_visible()
        page.evaluate("document.getElementById('hard-mode-toggle-button').click()")
        page.wait_for_function("NoyvjDifficulty.get('continuum') === 'hard'")
        page.evaluate("document.getElementById('hard-mode-toggle-button').click()")
        page.wait_for_function("NoyvjDifficulty.get('continuum') === 'normal'")
        assert page.errors == []
        browser.close()
