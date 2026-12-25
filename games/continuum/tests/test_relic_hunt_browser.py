"""R4-PO-2: the relic hunt in the real page, by keyboard, at phone and desktop widths."""

import pytest
from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


@pytest.mark.parametrize("width", [320, 1280])
def test_a_relic_is_picked_up_in_a_look_back_and_the_panel_fits(base, width):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, 800)
        page.wait_for_function("!!document.getElementById('museum-summary').textContent.match(/64/)", timeout=60000)
        page.evaluate("() => { const py = window.pyodide.globals; const c = py.get('runstate').campaign;"
                      " c.record_era_snapshot('tribal'); c.enter_revisit('tribal'); py.get('render')(); }")
        assert page.evaluate("document.querySelectorAll('#relic-finds .relic-glow').length") == 8
        assert "relics under Look Back: 8" in page.evaluate("document.getElementById('revisit-active-banner').textContent")
        if width < 640:  # the phone layout keeps Look Back on its own tab
            page.click("#cx-tab-lookback")
        page.evaluate("document.querySelector('#relic-tribal-seed_jar').focus()")
        assert page.evaluate("document.activeElement.id") == "relic-tribal-seed_jar"
        page.keyboard.press("Enter")
        page.wait_for_function("document.getElementById('museum-summary').textContent.includes('1 of 64')")
        assert page.evaluate("document.activeElement.id") == "relic-tribal-bone_whistle"
        assert "relics left: 7" in page.evaluate("document.getElementById('relic-finds').textContent")
        box = page.evaluate("(() => { const e = document.getElementById('revisit'); return [e.scrollWidth, e.clientWidth]; })()")
        assert box[0] <= box[1] + 1, box
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        assert not page.errors
        browser.close()
