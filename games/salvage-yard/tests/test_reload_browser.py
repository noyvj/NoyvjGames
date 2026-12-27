"""The real page in headless Chromium: regressions found by the second bug check."""

import json

import pytest
from browser_helpers import READY, open_game

playwright = pytest.importorskip("playwright.sync_api")

SAVE = {"schema": 1, "odd": {"count": 2, "recent": [1, 2]}}


def stored(page):
    return json.loads(page.evaluate("localStorage.getItem('salvage-yard:state')") or "{}")


def test_a_loaded_save_is_kept_in_this_browser(base):
    """The save widget calls load_state() directly; a reload right after must not bring the old game back."""
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_function("localStorage !== null && document.querySelector('#engine-status').textContent === ''")
            page.evaluate("window.pyodide.globals.get('load_state')(window.pyodide.toPy(%s))" % json.dumps(SAVE))
            assert stored(page) != {}
            before = stored(page)
            page.reload()
            page.wait_for_function(READY, timeout=90000)
            page.wait_for_function("document.querySelector('#announce') !== null")
            assert stored(page) == before
            assert page.page_errors == []
        finally:
            browser.close()


def test_no_narrow_touch_targets_in_settings_at_360(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        try:
            page.locator("#settings-toggle-button").click()
            narrow = page.evaluate("""() => [...document.querySelectorAll('.text-size-control button, #walk-open-button')]
                .map(b => [b.id, b.getBoundingClientRect().width]).filter(x => x[1] && x[1] < 43.5)""")
            assert narrow == []
        finally:
            browser.close()


@pytest.mark.parametrize("page_name,width,height", [("index.html", 360, 740), ("pc.html", 1440, 900), ("pc.html", 1280, 720)])
def test_a_suggestion_is_brought_into_view(base, page_name, width, height):
    """The button is under the whole bench and the words were above it, off the screen."""
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        try:
            page.goto(base + page_name + "#play")
            page.wait_for_function(READY, timeout=90000)
            skip = page.locator("#tutorial-overlay button", has_text="Skip")
            if skip.count() and skip.first.is_visible():
                skip.first.click()
            page.click("#idle-start-button")
            page.click("#hint-button")
            assert page.text_content("#feedback") != ""
            assert page.evaluate("""() => { const e = document.querySelector('#feedback'), r = e.getBoundingClientRect();
                return e.contains(document.elementFromPoint(r.x + 20, r.y + 8)); }""")
        finally:
            browser.close()
