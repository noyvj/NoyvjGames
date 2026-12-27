"""The real page in headless Chromium: regressions found by the second bug check."""

import json

import pytest
from browser_helpers import READY, open_game

playwright = pytest.importorskip("playwright.sync_api")

SAVE = {"schema": 1, "walks": {"count": 2, "recent": [1, 2]}}


def stored(page):
    return json.loads(page.evaluate("localStorage.getItem('fogwalk:state')") or "{}")


def test_a_loaded_save_is_kept_in_this_browser(base):
    """The save widget calls load_state() directly; a reload right after must not bring the old game back."""
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_function("localStorage !== null && document.querySelector('#engine-status').textContent === ''")
            page.evaluate("window.pyodide.globals.get('load_state')(window.pyodide.toPy(%s))" % json.dumps(SAVE))
            assert stored(page) != {}
            assert page.locator("#stat-walks").inner_text() == "2", "the page redrew"
            before = stored(page)
            page.reload()
            page.wait_for_function(READY, timeout=90000)
            page.wait_for_function("document.querySelector('#announce') !== null")
            assert stored(page) == before
            assert page.page_errors == []
        finally:
            browser.close()
