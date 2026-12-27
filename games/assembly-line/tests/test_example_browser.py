"""The real page in headless Chromium: build a line by tapping and by keyboard, run it, reload, a narrow screen and a loaded save."""

import json

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def reference(page, fid, metric="cost"):
    """[[anchor, tool, dir]] of a stored design, in the order the parts meet the pieces."""
    code = ("import json, hints\nw = hints.reference(%r, %r)\n"
            "json.dumps([[a, w[a][0], w[a][1]] for a in hints.in_walk_order(%r, w)])" % (fid, metric, fid))
    return json.loads(page.evaluate("code => window.pyodide.runPython(code)", code))


def tap(page, cell, tool, d):
    page.locator('#palette [data-tool="%s"]' % tool).click()
    page.locator('#dir-bar [data-dir="%d"]' % d).click()
    page.locator('#floor [data-cell="%d"]' % cell).click()


def skip_tutorial(page):
    if page.get_by_test_id("tutorial-skip").count():
        page.get_by_test_id("tutorial-skip").click()


def test_a_line_built_by_tapping_ships_and_survives_a_reload(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#board button")
            skip_tutorial(page)
            page.get_by_test_id("assembly-line-start").click()
            for cell, tool, d in reference(page, "o1-1"):
                tap(page, cell, tool, d)
            page.get_by_test_id("assembly-line-run").click()
            assert page.locator("#feedback").inner_text().startswith("Delivered: one toy plank")
            assert page.locator("#goal-row .medal.held").count() == 3
            assert page.locator("#stat-toys").inner_text() == "1/36" and page.locator("#stat-medals").inner_text() == "3/108"
            assert "Achievement unlocked" in page.locator("#toast").inner_text()
            page.reload()
            page.wait_for_function("document.querySelector('#stat-toys').textContent === '1/36'", timeout=90000)
            page.locator("#book-toggle-button").click()
            assert page.locator("#book-list .design-card").count() == 1
            page.locator("#shelf-toggle-button").click()
            assert page.locator("#shelf-list .collect-card.seen").count() == 1
            assert page.page_errors == []
        finally:
            browser.close()


def test_keyboard_building_suggestions_and_stepping_back(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#board button")
            skip_tutorial(page)
            page.get_by_test_id("assembly-line-order-o1-1").click()
            page.locator("#floor [data-cell='0']").focus()
            page.keyboard.press("ArrowRight")
            assert page.evaluate("document.activeElement.getAttribute('data-cell')") == "1"
            page.keyboard.press("1")
            page.keyboard.press("Enter")
            assert "belt" in page.locator("#floor [data-cell='1']").get_attribute("aria-label")
            page.keyboard.press("r")
            assert "facing down" in page.locator("#floor [data-cell='1']").get_attribute("aria-label")
            page.keyboard.press("u")
            assert "facing right" in page.locator("#floor [data-cell='1']").get_attribute("aria-label")
            page.keyboard.press("Delete")
            assert "empty" in page.locator("#floor [data-cell='1']").get_attribute("aria-label")
            page.keyboard.press("h")
            assert page.locator("#hint-text").is_visible() and page.locator("#floor .cell.hinted").count() == 1
            for _ in range(20):
                page.keyboard.press("h")
            page.keyboard.press("g")
            assert page.locator("#feedback").inner_text().startswith("Delivered")
            assert page.page_errors == []
        finally:
            browser.close()


def test_a_360_pixel_screen_has_no_sideways_scroll_and_a_save_loads(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        try:
            page.wait_for_selector("#board button")
            skip_tutorial(page)
            for fid in ("o5-2", "o6-6"):
                page.get_by_test_id("assembly-line-order-" + fid).click()
                assert page.evaluate("document.documentElement.scrollWidth") <= 360, fid
                box = page.locator("#floor [data-cell='0']").bounding_box()
                assert box["width"] >= 36, box
            page.evaluate("""() => { const state = window.pyodide.globals.get('load_state');
              state(window.pyodide.toPy({schema: 1, medals: {'o1-1': ['cost']}, current: 'free'})); }""")
            page.wait_for_function("document.querySelector('#run-title').textContent === 'Free Floor'")
            assert page.locator("#stat-medals").inner_text() == "1/108"
            assert page.evaluate("document.documentElement.scrollWidth") <= 360
            assert page.page_errors == []
        finally:
            browser.close()
