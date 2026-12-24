"""R4-HRPC-5 on the Desktop page: the history list, Ctrl+Z and Ctrl+Y."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

CELL = ("(xy) => { const s = document.querySelector('#board-holder svg'), "
        "T = parseFloat(document.getElementById('hr-cursor').getAttribute('width')), m = s.getScreenCTM(); "
        "return [m.a * (xy[0] + 0.5) * T + m.e, m.d * (xy[1] + 0.5) * T + m.f]; }")


def test_ctrl_z_ctrl_y_and_the_list_move_through_the_history(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.goto(base + "pc.html#play")
        page.wait_for_function("document.getElementById('engine-status').textContent === ''", timeout=90000)
        page.wait_for_selector("#history-list button")
        assert page.is_disabled("#history-undo-button") and page.is_disabled("#history-redo-button")
        page.mouse.move(*page.evaluate(CELL, [3, 0]))
        page.mouse.down()
        page.mouse.move(*page.evaluate(CELL, [2, 0]))
        page.mouse.up()
        lines = page.locator("#hr-lines g.hr-line")
        assert lines.count() == 1 and page.locator("#history-list button").count() == 2
        page.keyboard.press("Control+z")
        assert lines.count() == 0 and not page.is_disabled("#history-redo-button")
        page.keyboard.press("Control+y")
        assert lines.count() == 1
        page.click("#history-list li:last-child button")
        assert lines.count() == 0
        page.click("#history-redo-button")
        assert lines.count() == 1
        assert page.page_errors == []
        browser.close()
