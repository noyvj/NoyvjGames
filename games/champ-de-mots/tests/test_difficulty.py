"""AN-17: Easy is "Always multiple choice", Hard is Hardcore mode, Normal is both off."""

from playwright.sync_api import sync_playwright

from browser_helpers import open_game


def test_the_levels_drive_the_two_existing_settings(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_selector("#difficulty-slot .noyvj-diff")
        box = "document.getElementById('always-mc-checkbox').checked"
        hard = "window.pyodide.runPython('import champ_runstate; champ_runstate.HARDCORE')"
        page.evaluate("NoyvjDifficulty.set('champ-de-mots', 'easy')")
        assert page.evaluate(box) and not page.evaluate(hard)
        page.evaluate("NoyvjDifficulty.set('champ-de-mots', 'hard')")
        assert not page.evaluate(box) and page.evaluate(hard)
        page.evaluate("NoyvjDifficulty.set('champ-de-mots', 'normal')")
        assert not page.evaluate(box) and not page.evaluate(hard)
        assert page.errors == []
        browser.close()
