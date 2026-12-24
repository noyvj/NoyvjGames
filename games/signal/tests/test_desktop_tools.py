"""Desktop page tools: pencil notes, Ctrl+Z / Ctrl+Y and the move history (R4-SIPC-4)."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

CELL = "#board .cell[data-r='{}'][data-c='{}']"


def _open_desktop(p, base, width=1280, height=800):
    browser, page = open_game(p, base, width, height)
    page.goto(base + "pc.html#play")
    page.wait_for_function("window.SignalPage && window.SignalPage.engineReady", timeout=90000)
    page.wait_for_selector("#move-history", state="attached")
    return browser, page


def _marks(page):
    return page.evaluate("window.SignalPage.view.marks.map(m => m.join(','))")


def _has(page, r, c, cls):
    return page.eval_on_selector(CELL.format(r, c), "(n, cls) => n.classList.contains(cls)", cls)


def test_right_click_is_a_pencil_note_and_undo_redo_walk_the_history(base):
    with sync_playwright() as p:
        browser, page = _open_desktop(p, base)
        page.click(CELL.format(3, 3), button="right")
        assert _has(page, 3, 3, "maybe") and _marks(page) == []      # a note, never a marker
        page.focus(CELL.format(2, 2))
        page.keyboard.press("Space")
        page.wait_for_function("window.SignalPage.view.marks.length === 1")
        page.wait_for_function("document.querySelectorAll('#move-history li').length === 2")
        page.keyboard.press("Control+z")
        assert _marks(page) == []
        page.keyboard.press("Control+z")
        assert not _has(page, 3, 3, "maybe")
        page.keyboard.press("Control+y")
        page.keyboard.press("Control+y")
        assert _marks(page) == ["2,2"] and _has(page, 3, 3, "maybe")
        page.click("#move-history li:first-child button")            # back to just after the note
        assert _marks(page) == [] and _has(page, 3, 3, "maybe")
        page.click("#redo-button")
        page.click("#clear-marks-button")
        page.wait_for_function("document.querySelectorAll('#move-history li').length === 3")
        page.click("#undo-button")
        assert _marks(page) == ["2,2"]
        page.focus(CELL.format(5, 5))
        page.keyboard.press("p")
        assert _has(page, 5, 5, "maybe")
        page.reload()                                                 # notes are kept on this device
        page.wait_for_function("window.SignalPage && window.SignalPage.engineReady", timeout=90000)
        page.wait_for_function("document.querySelector(\"#board .cell[data-r='5'][data-c='5']\").classList.contains('maybe')")
        assert page.page_errors == []
        browser.close()


def test_holding_space_overlays_the_reach_rings_and_a_tap_still_marks(base):
    with sync_playwright() as p:
        browser, page = _open_desktop(p, base)
        page.click(CELL.format(4, 4))
        page.wait_for_function("window.SignalPage.view.pings.length === 1")
        page.focus(CELL.format(2, 2))
        page.keyboard.down("Space")
        page.wait_for_selector("#board .reach-ring-layer polygon", state="attached")
        assert page.locator("#board .reach-badge").count() > 0
        assert page.inner_text("#reach-summary")
        page.keyboard.up("Space")
        assert page.locator("#board .reach-ring-layer").count() == 0
        assert _marks(page) == []                                     # a hold is not a mark
        page.focus(CELL.format(2, 2))
        page.keyboard.press("Space")
        page.wait_for_function("window.SignalPage.view.marks.length === 1")
        page.click("#reach-button")                                   # pinned on, survives a redraw
        page.click(CELL.format(6, 6))
        page.wait_for_function("window.SignalPage.view.pings.length === 2")
        page.wait_for_selector("#board .reach-ring-layer polygon", state="attached")
        page.click("#reach-button")
        assert page.locator("#board .reach-badge").count() == 0
        assert page.page_errors == []
        browser.close()
