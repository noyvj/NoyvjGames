"""R4-HRPC-3 on the page: right-click, the L key and the chip button lock a finished line; dragging then leaves it alone."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

FIRST_LINE = ("() => { const b = window.pyodide.runPython("
              "'import json; json.dumps([list(p) for p in game.board.solution[game.board.lines[0]]])'); return JSON.parse(b); }")
CELL = ("(xy) => { const s = document.querySelector('#board-holder svg'), "
        "T = parseFloat(document.getElementById('hr-cursor').getAttribute('width')), m = s.getScreenCTM(); "
        "return [m.a * (xy[0] + 0.5) * T + m.e, m.d * (xy[1] + 0.5) * T + m.f]; }")


def _draw(page, path):
    start = page.evaluate(CELL, path[0])
    page.mouse.move(*start)
    page.mouse.down()
    for cell in path[1:]:
        page.mouse.move(*page.evaluate(CELL, cell))
    page.mouse.up()


def test_right_click_key_and_button_lock_a_line(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.goto(base + "pc.html#play")
        page.wait_for_function("document.getElementById('engine-status').textContent === ''", timeout=90000)
        path = page.evaluate(FIRST_LINE)
        letter = page.evaluate("document.querySelector('#line-chips button').dataset.testid").rsplit("-", 1)[1]
        _draw(page, path)
        lock = page.locator("#lock-" + letter)
        assert lock.get_attribute("aria-pressed") == "false"
        page.mouse.click(*page.evaluate(CELL, path[1]), button="right")
        page.wait_for_selector("#hr-lines .hr-lock", state="attached")
        assert lock.get_attribute("aria-pressed") == "true"
        page.mouse.click(*page.evaluate(CELL, path[1]))
        assert page.locator('#hr-lines g.hr-line[data-line="%s"]' % letter).count() == 1
        assert "locked" in page.inner_text("#board-line")
        lock.click()
        assert page.locator("#hr-lines .hr-lock").count() == 0
        page.focus("#board-holder")
        for _ in range(12):
            page.keyboard.press("ArrowUp")
            page.keyboard.press("ArrowLeft")
        for _ in range(path[0][0]):
            page.keyboard.press("ArrowRight")
        for _ in range(path[0][1]):
            page.keyboard.press("ArrowDown")
        page.keyboard.press("l")
        page.wait_for_selector("#hr-lines .hr-lock", state="attached")
        assert page.page_errors == []
        browser.close()


def test_the_classic_phone_page_shows_no_lock_buttons(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        path = page.evaluate(FIRST_LINE)
        _draw(page, path)
        assert page.locator("#line-chips .lock-btn").count() == 0
        browser.close()
