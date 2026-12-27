"""Work on the bench survives a reload, and the Desktop page scrolls rather than overlaps in a narrow window."""

import pytest
from browser_helpers import open_game


def ready(page):
    page.wait_for_selector("#board button", timeout=90000)
    skip = page.get_by_test_id("tutorial-skip")
    if skip.count() and skip.is_visible():
        skip.click()


def test_samples_on_the_pans_and_a_loaded_save_survive_a_reload(base):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            ready(page)
            page.locator('#board [data-key="sample-0"]').click()
            board = page.locator("#board").inner_text()
            page.reload()
            ready(page)
            assert page.locator("#board").inner_text() == board
            # what the save widget does with a loaded save
            page.evaluate("() => window.pyodide.globals.get('load_state')(window.pyodide.toPy({moves: 41}))")
            assert page.locator("#stat-moves").inner_text() == "41"
            page.reload()
            ready(page)
            assert page.locator("#stat-moves").inner_text() == "41"
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_desktop_page_in_a_narrow_window_stacks_without_overlapping(base):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        try:
            page.goto(base + "pc.html#play")
            ready(page)
            stage = page.locator("#pc-stage").bounding_box()
            board = page.locator("#board-panel").bounding_box()
            side = page.locator("#pc-side").bounding_box()
            assert board["y"] + board["height"] <= side["y"] + 1
            assert stage["y"] + stage["height"] <= side["y"] + 1
            page.locator('#level-chapters [data-level]').last.click()
            assert page.evaluate("document.documentElement.scrollWidth") <= 360
            assert page.page_errors == []
        finally:
            browser.close()
