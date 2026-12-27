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
    """A first-level piece laid on its own in a turn that matters: (move, covered squares, square to tap)."""
    for level in [lv for c in rules.CHAPTERS for lv in c["levels"]]:
        for letter in sorted(rules.info(level)[1]):
            for turns in (1, 2, 3):
                if rules.shape(level, letter, turns) == rules.shape(level, letter, 0):
                    continue
                for r in range(len(level["picture"])):
                    for c in range(len(level["picture"][0])):
                        move = {"do": "place", "piece": letter, "turns": turns, "r": r, "c": c}
                        work = rules.move(level, rules.start(level), move)[0]
                        if work is not None:
                            cells = rules.board(level, work, {})["cells"]
                            covered = [(y, x) for y, row in enumerate(cells) for x, cell in enumerate(row) if cell and cell["piece"] == letter]
                            return level, move, work, covered[0], (r, c)


def test_a_lifted_letter_keeps_its_turn_after_a_reload(base):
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
