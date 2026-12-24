"""R4-SIPC-9: sweeping the held mouse button places real markers on the Desktop page, and never pings."""
import pytest
from browser_helpers import open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def cell(page, r, c):
    box = page.locator("#board .cell[data-r='%d'][data-c='%d']" % (r, c)).bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def sweep(page, cells):
    page.mouse.move(*cell(page, *cells[0]))
    page.mouse.down()
    for spot in cells[1:]:
        page.mouse.move(*cell(page, *spot), steps=8)   # a real pointer passes over the tiles in between
    page.mouse.up()
    page.wait_for_timeout(400)


def test_a_sweep_places_and_lifts_markers_and_never_pings(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width=1280, height=800)
        page.goto(base + "pc.html#play")
        page.wait_for_function("window.SignalPage && window.SignalPage.engineReady && window.SignalPage.view", timeout=90000)
        marks = "window.SignalPage.view.marks.length"
        row = [(2, 1), (2, 2)]   # the daily allows as many markers as transmitters, at least two
        sweep(page, row)   # ping tool: a drag does nothing
        assert page.evaluate(marks) == 0 and page.evaluate("window.SignalPage.view.pings.length") == 0
        page.evaluate("window.SignalPage.tool = 'mark'")
        sweep(page, row)
        assert page.evaluate(marks) == 2
        sweep(page, row + [(2, 1)])   # back to the first tile: lifted once, not toggled again by the click
        assert page.evaluate(marks) == 0
        assert page.evaluate("window.SignalPage.view.pings.length") == 0
        assert page.page_errors == []
        browser.close()
