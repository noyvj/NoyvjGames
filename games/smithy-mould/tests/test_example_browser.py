"""The real page in headless Chromium: the engine boots, the puzzle can be finished through the page, and both layouts fit."""

import pytest
from browser_helpers import open_game


@pytest.mark.parametrize("width,height", [(1280, 800), (360, 760)])
def test_a_level_can_be_finished_on_the_page(base, width, height):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        try:
            page.wait_for_selector("#board button")
            skip = page.get_by_test_id("tutorial-skip")
            if skip.count() and skip.is_visible():
                skip.click()
            for _ in range(3):
                page.locator("#hint-button").click()
            page.locator("#set-answer-button").click()
            assert page.locator("#done-card").is_visible()
            assert page.locator("#stat-solved").inner_text().startswith("1/")
            page.locator("#undo-button").click()
            assert not page.locator("#done-card").is_visible()
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_desktop_page_boots_without_scrolling(base):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 800)
        try:
            page.goto(base + "pc.html#play")
            page.wait_for_selector("#board button", timeout=90000)
            assert page.evaluate("document.documentElement.scrollWidth <= 1280 && document.documentElement.scrollHeight <= 800")
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_widest_mould_keeps_44px_squares_on_a_narrow_desktop_page(base):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        try:
            page.goto(base + "pc.html#play")
            page.wait_for_selector("#board .grid button", timeout=90000)
            page.evaluate("""() => {
                const id = window.pyodide.runPython("import levels\\nlevels.CHAPTERS[-1]['levels'][-1]['id']");
                window.pyodide.globals.get('handle')(JSON.stringify({action: 'level', id}));
            }""")
            page.evaluate("window.workshopRefresh()")
            widths = page.evaluate("[...document.querySelectorAll('#board .grid button')].map(b => b.getBoundingClientRect().width)")
            assert min(widths) >= 43.5
        finally:
            browser.close()
