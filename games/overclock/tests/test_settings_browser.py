"""Settings, effects off, story off by default, difficulty, confirm dialogs and Start over, in the real page."""

from browser_helpers import open_game
from playwright.sync_api import sync_playwright


def attr(page, name):
    return page.evaluate("document.documentElement.getAttribute('%s')" % name)


def test_effects_switch_off_and_story_starts_off(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            assert attr(page, "data-story-text") == "off"
            page.click("#settings-toggle-button")
            for box, name, off in (("#animate-checkbox", "data-animate", "off"), ("#glow-checkbox", "data-glow", "off"),
                                   ("#shake-checkbox", "data-shake", "off")):
                page.uncheck(box)
                assert attr(page, name) == off
            page.check("#list-view-checkbox")
            assert page.eval_on_selector("#ring .slot", "e => getComputedStyle(e).position") == "static"
            page.click("#display-reset-button")
            assert attr(page, "data-glow") == "on" and attr(page, "data-list-view") == "off"
            assert page.page_errors == []
        finally:
            browser.close()


def test_difficulty_confirms_and_start_over(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.evaluate("window.NoyvjDifficulty.set('overclock', 'hard')")
            page.click('[data-sector="s01"]')
            assert page.inner_text("#hull-num") == "30/30"
            page.click("#engage-button")
            page.click("#fire-button")
            page.click("#retry-button")                       # asks first
            page.get_by_role("button", name="Restart", exact=True).click()
            assert page.is_visible("#engage-button")
            page.click("#leave-button")
            page.get_by_role("button", name="Leave", exact=True).last.click()
            assert page.is_visible("#chart")
            page.click("#settings-toggle-button")
            page.click("#reset-button")
            page.get_by_role("button", name="Erase it").click()
            assert page.inner_text("#stat-medals") == "0/36"
            assert page.page_errors == []
        finally:
            browser.close()
