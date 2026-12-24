"""The real page: solve a sheet, reload and find it still ticked."""

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


def test_solve_a_sheet_and_reload(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.fill("#answer-input", "44")
        page.click("#check-button")
        assert "Not yet" in page.inner_text("#feedback")
        page.fill("#answer-input", "45")
        page.click("#check-button")
        page.wait_for_selector("#ticked-note:visible")
        assert page.inner_text("#stat-ticked") == "1"
        assert page.locator(".seg.lit").count() == 1
        page.reload()
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        page.wait_for_selector("#ticked-note:visible")
        assert page.inner_text("#stat-ticked") == "1" and not page.page_errors, page.page_errors
        page.set_viewport_size({"width": 320, "height": 700})
        assert page.evaluate("document.documentElement.scrollWidth <= 320"), "no sideways scroll at 320 pixels"
        browser.close()
