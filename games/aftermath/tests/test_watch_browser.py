"""QI-55 / QI-56 in a real browser at 320px: watch mode (step, stop, save untouched) and the notes."""

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import open_game  # noqa: E402

SAVE = "() => { const p = pyodide.globals.get('get_state')(); const s = JSON.stringify(p.toJs({dict_converter: Object.fromEntries})); p.destroy(); return s; }"
FITS = "() => document.documentElement.scrollWidth <= window.innerWidth"


# At 320px the page's own docked buttons and Main menu button float over the toolbar at some scroll positions.
CLEAR = """id => { const b = document.getElementById(id);
  for (let y = 60; y < innerHeight - 40; y += 20) {
    scrollBy(0, b.getBoundingClientRect().y - y);
    const r = b.getBoundingClientRect();
    if (b.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2))) return true;
  }
  return false; }"""


def test_watch_mode_and_strategy_notes_at_320px(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=700)
        page.evaluate("() => { const t = document.getElementById('tutorial-overlay'); if (t) t.remove(); }")
        assert page.evaluate(CLEAR, "strategy-toggle-button")
        page.click("#strategy-toggle-button")
        page.wait_for_selector("#noyvj-strategy li h3")
        assert page.locator("#noyvj-strategy li p:visible").count() == 0
        page.locator("#noyvj-strategy li button").first.click()
        assert page.locator("#noyvj-strategy li p:visible").count() == 1 and page.evaluate(FITS)
        page.keyboard.press("Escape")

        before = page.evaluate(SAVE)
        assert page.evaluate(CLEAR, "watch-toggle-button")
        page.click("#watch-toggle-button")
        page.wait_for_selector("#noyvj-watch-bar:visible")
        assert page.evaluate(FITS)
        page.evaluate("NoyvjWatch.setSeconds(0.2)")
        page.wait_for_function("document.querySelector('#noyvj-watch-bar .nw-line').textContent.startsWith('Event')")
        page.wait_for_timeout(2500)
        assert page.evaluate(SAVE) == before
        assert not page.locator("#noyvj-sandbox-banner").is_visible()
        page.click("#noyvj-watch-bar .nw-stop")
        assert page.evaluate(SAVE) == before
        assert page.locator("#noyvj-watch-bar").is_hidden()
        assert page.errors == [], page.errors
        browser.close()
