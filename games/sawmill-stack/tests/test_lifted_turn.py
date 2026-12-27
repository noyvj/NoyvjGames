"""A piece lifted after a reload comes back turned as it was hanging, so tapping the same square puts it back."""

import json

import pytest
import rules
from browser_helpers import open_game


def ready(page):
    page.wait_for_selector("#board button", timeout=90000)
    skip = page.get_by_test_id("tutorial-skip")
    if skip.count() and skip.is_visible():
        skip.click()


def turned_placement():
    """A lopsided log dropped flipped on its own: (move, a square of it, a square of its column to tap)."""
    for level in [lv for c in rules.CHAPTERS for lv in c["levels"]]:
        for i, weights in enumerate(level["logs"]):
            if list(weights) == list(weights)[::-1]:
                continue
            for col in range(level["width"]):
                move = {"do": "drop", "log": i, "col": col, "flip": 1}
                work = rules.move(level, rules.start(level), move)[0]
                if work is not None:
                    bottom = level["height"] - 1   # drawn top row first
                    return level, move, work, (bottom, col), (bottom, col)


def test_a_lifted_log_keeps_its_turn_after_a_reload(base):
    playwright = pytest.importorskip("playwright.sync_api")
    level, move, placed, lift, tap = turned_placement()
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            ready(page)
            page.locator('#level-chapters [data-level="%s"]' % level["id"]).click()
            state = {"current": level["id"], "work": {level["id"]: placed}}
            page.evaluate("s => window.pyodide.globals.get('load_state')(window.pyodide.toPy(s))", state)
            page.reload()
            ready(page)
            drawn = page.locator("#board .grid").first.inner_html()
            page.locator('#board [data-key="cell-%d-%d"]' % lift).click()
            assert page.locator("#board .grid").first.inner_html() != drawn
            page.locator('#board [data-key="cell-%d-%d"]' % tap).click()
            work = page.evaluate("id => window.pyodide.runPython('import json; json.dumps(workshop.work_of(' + JSON.stringify(id) + '))')", level["id"])
            assert json.loads(work) == placed
            assert page.page_errors == []
        finally:
            browser.close()
