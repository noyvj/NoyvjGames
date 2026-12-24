"""QI-55 / QI-56 in a real browser at 320px: the watch bar (start, step, stop, guard, reduced motion) and the notes."""

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import open_game  # noqa: E402

SAVE = "() => { const p = pyodide.globals.get('get_state')(); const s = JSON.stringify(p.toJs({dict_converter: Object.fromEntries})); p.destroy(); return s; }"
STORE = "() => JSON.stringify(Object.entries(localStorage).filter(([k]) => k.startsWith('continuum')).sort())"
FITS = "() => document.documentElement.scrollWidth <= window.innerWidth"


def test_watch_mode_and_strategy_notes_at_320px(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=700)
        page.evaluate("() => window.GameTutorial && document.getElementById('tutorial-overlay') && "
                      "document.getElementById('tutorial-overlay').remove()")
        page.wait_for_timeout(700)
        if page.locator("#cx-scene-town").is_visible():  # phones open on the full-screen scene (R4-COMO-1)
            page.click("#cx-scene-town")
        if page.locator("#cx-firstrun").is_visible():  # a first visit on a phone offers display choices (R4-COMO-5)
            page.click("#cx-firstrun .cx-firstrun-done")
        before, store = page.evaluate(SAVE), page.evaluate(STORE)

        page.click("#strategy-toggle-button")
        page.wait_for_selector("#noyvj-strategy li h3")
        assert page.locator("#noyvj-strategy li p:visible").count() == 0  # nothing spoiled until asked
        page.locator("#noyvj-strategy li button").first.click()
        assert "Foragers" in page.locator("#noyvj-strategy li p:visible").inner_text()
        assert page.evaluate(FITS)
        page.keyboard.press("Escape")
        assert page.locator("#noyvj-strategy").is_hidden()

        page.click("#watch-toggle-button")
        page.wait_for_selector("#noyvj-watch-bar:visible")
        assert page.evaluate("NoyvjWatch.seconds()") == 6
        assert page.evaluate(FITS)
        for _ in range(12):
            page.evaluate("NoyvjWatch.step()")
        assert page.inner_text("#season-display") == "Season 13"
        assert page.evaluate(SAVE) == before
        page.click("#speed-4x-button")  # held back: the game's own buttons wait
        assert page.get_attribute("#speed-4x-button", "aria-pressed") == "false"
        page.keyboard.press("p")
        assert page.inner_text("#season-clock-display").startswith("Watch mode")
        page.click("#noyvj-watch-bar .nw-stop")
        assert page.locator("#noyvj-watch-bar").is_hidden()
        assert page.inner_text("#season-display") == "Season 1"
        assert page.evaluate(SAVE) == before and page.evaluate(STORE) == store

        page.emulate_media(reduced_motion="reduce")
        page.click("#watch-toggle-button")
        assert page.evaluate("NoyvjWatch.seconds()") == 12
        page.keyboard.press("Escape")
        assert page.evaluate("NoyvjWatch.active()") is False
        assert page.errors == []
        browser.close()
