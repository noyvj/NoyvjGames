"""QI-55 / QI-56 in a real browser at 320px: watch mode (step, stop, save untouched) and the notes."""

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import open_game  # noqa: E402

SAVE = "() => { const p = pyodide.globals.get('get_state')(); const s = JSON.stringify(p.toJs({dict_converter: Object.fromEntries})); p.destroy(); return s; }"
FITS = "() => document.documentElement.scrollWidth <= window.innerWidth"


def test_watch_mode_and_strategy_notes_at_320px(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=700)
        page.evaluate("() => { const t = document.getElementById('tutorial-overlay'); if (t) t.remove(); }")
        # the fixed phone dock covers the middle of the screen: scroll the button up under the top bar first
        page.evaluate("window.scrollBy(0, document.getElementById('strategy-toggle-button').getBoundingClientRect().y - 70)")
        page.click("#strategy-toggle-button")
        page.wait_for_selector("#noyvj-strategy li h3")
        assert page.locator("#noyvj-strategy li p:visible").count() == 0
        page.locator("#noyvj-strategy li button").first.click()
        assert page.locator("#noyvj-strategy li p:visible").count() == 1 and page.evaluate(FITS)
        page.keyboard.press("Escape")

        before = page.evaluate(SAVE)
        # the fixed phone dock covers the middle of the screen: scroll the button up under the top bar first
        page.evaluate("window.scrollBy(0, document.getElementById('watch-toggle-button').getBoundingClientRect().y - 70)")
        page.click("#watch-toggle-button")
        page.wait_for_selector("#noyvj-watch-bar:visible")
        assert page.evaluate(FITS)
        page.evaluate("NoyvjWatch.setSeconds(0.2)")
        page.wait_for_function("document.querySelector('#noyvj-watch-bar .nw-line').textContent.startsWith('Season')")
        page.wait_for_timeout(2500)
        assert page.evaluate(SAVE) == before
        assert not page.locator("#noyvj-sandbox-banner").is_visible()
        page.click("#noyvj-watch-bar .nw-stop")
        assert page.evaluate(SAVE) == before
        assert page.locator("#noyvj-watch-bar").is_hidden()
        assert page.page_errors == []
        browser.close()
