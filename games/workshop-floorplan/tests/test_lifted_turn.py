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
    """A room laid on its own, turned: (move, a covered square, the square to tap)."""
    for level in [lv for c in rules.CHAPTERS for lv in c["levels"]]:
        for i, (_, height, width, _needs) in enumerate(level["rooms"]):
            if height == width:
                continue
            for r in range(len(level["plan"])):
                for c in range(len(level["plan"][0])):
                    move = {"do": "place", "room": i, "turned": 1, "r": r, "c": c}
                    work = rules.move(level, rules.start(level), move)[0]
                    if work is not None:
                        return level, move, work, (r, c), (r, c)


def test_a_lifted_room_keeps_its_turn_after_a_reload(base):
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
