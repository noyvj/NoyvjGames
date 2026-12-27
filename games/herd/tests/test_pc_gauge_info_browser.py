"""Desktop: the info buttons under the gauge are not covered by the note that follows them."""

import pytest

from browser_helpers import open_game


def test_gauge_info_buttons_are_clickable(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        page.goto(base + "pc.html#play")
        page.wait_for_selector("#pc-stage #gauge-section", state="attached", timeout=90000)
        page.wait_for_function("!!window.pyodide && !!window.pyodide.globals.get('get_state')", timeout=90000)
        page.wait_for_timeout(1500)
        summaries = page.locator("#gauge-section > .info-toggle > summary")
        assert summaries.count() >= 1
        for i in range(summaries.count()):
            summaries.nth(i).click(timeout=3000)
        browser.close()
