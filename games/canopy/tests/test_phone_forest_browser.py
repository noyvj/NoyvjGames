"""R4-CAMO-1, 2 and 10 on a real phone-width page: the thumb-sized forest, the row swipe and the pull-down Tend All."""
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from phone_helpers import open_phone, touch  # noqa: E402


def box(page, selector):
    return page.eval_on_selector(selector, "e => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }")


def test_big_forest_gets_thumb_sized_plots_that_zoom_and_pan(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, width=320)
        page.select_option("#grid-size-select", "large")
        confirm = page.locator("#confirm-dialog-confirm")
        if confirm.is_visible():
            confirm.click()
        page.wait_for_timeout(500)
        assert box(page, "#plot-0")[2] >= 44
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.eval_on_selector("#forest-viewport", "e => e.scrollWidth > e.clientWidth")
        page.click("#forest-tools button[aria-label='Fit the whole forest']")
        page.wait_for_timeout(300)
        assert page.eval_on_selector("#forest-viewport", "e => e.scrollWidth <= e.clientWidth + 1")
        page.click("#forest-tools button[aria-label='Zoom in']")
        page.click("#forest-tools button[aria-label='Zoom in']")
        before = box(page, "#plot-0")[2]
        # Pinch outwards, then drag two fingers to the left.
        page.eval_on_selector("#forest-viewport", "e => e.scrollIntoView({block: 'center'})")
        x, y, w, h = box(page, "#forest-viewport")
        cx, cy = x + w / 2, y + h / 2
        touch(page, [[(cx - 30, cy), (cx + 30, cy)], [(cx - 50, cy), (cx + 50, cy)], [(cx - 70, cy), (cx + 70, cy)]])
        page.wait_for_timeout(300)
        assert box(page, "#plot-0")[2] > before
        left = page.eval_on_selector("#forest-viewport", "e => e.scrollLeft")
        touch(page, [[(cx, cy), (cx + 60, cy)], [(cx - 40, cy), (cx + 20, cy)], [(cx - 80, cy), (cx - 20, cy)]])
        assert page.eval_on_selector("#forest-viewport", "e => e.scrollLeft") > left
        assert page.page_errors == []
        browser.close()


def test_wide_screens_keep_the_plain_grid(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, width=1100, height=800)
        assert page.query_selector("#forest-viewport") is None
        browser.close()


def test_swiping_right_along_a_row_queues_tend_and_a_left_swipe_does_nothing(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        page.eval_on_selector("#forest-viewport", "e => e.scrollIntoView({block: 'center'})")
        x0, y0, w, h = box(page, "#plot-6")
        y = y0 + h / 2
        right = box(page, "#plot-9")[0] + w / 2

        def queued():
            return page.evaluate("window.pyodide.globals.get('tend_queue_length')()")

        # Right to left: nothing is committed.
        touch(page, [[(right, y)], [(right - 60, y)], [(x0 + w / 2, y)]])
        assert queued() == 0 and page.query_selector(".plot-tended") is None
        # Left to right across four plots: one is tended at once, the rest wait their turn.
        touch(page, [[(x0 + w / 2, y)], [(x0 + 80, y)], [(right, y)]])
        assert queued() == 3
        assert page.get_attribute("#plot-6", "class").count("plot-tended") == 1
        assert page.query_selector("#plot-9.plot-tend-queued")
        assert page.query_selector(".plot-selected") is None, "a swipe must not also select a plot"
        page.click("#tend-queue-stop")
        assert queued() == 0
        assert page.page_errors == []
        browser.close()


def test_tend_row_button_is_the_tap_and_keyboard_way(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        page.click("#plot-14", force=True)
        page.focus("#forest-tools button[aria-label=\"Queue Tend on the selected plot's row\"]")
        page.keyboard.press("Enter")
        page.wait_for_timeout(300)
        assert page.evaluate("window.pyodide.globals.get('tend_queue_length')()") == 5
        assert page.page_errors == []
        browser.close()


def test_pulling_the_handle_asks_first_and_a_tap_queues_the_whole_forest(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, width=320)
        page.eval_on_selector("#tend-all-pull", "e => e.scrollIntoView({block: 'center'})")
        x, y, w, h = box(page, "#tend-all-pull")
        x, y = x + w / 2, y + h / 2
        touch(page, [[(x, y)], [(x, y + 30)], [(x, y + 70)]])
        page.wait_for_selector("#tend-all-sheet")
        assert page.evaluate("window.pyodide.globals.get('tend_queue_length')()") == 0, "the pull alone queues nothing"
        page.click("#tend-all-sheet button[aria-label='Queue Tend on every standing plot']")
        assert "Queued Tend for 36 plots" in page.inner_text("#tend-all-sheet")
        assert page.evaluate("window.pyodide.globals.get('tend_queue_length')()") == 35
        page.keyboard.press("Escape")
        assert page.query_selector("#tend-all-sheet") is None
        assert page.page_errors == []
        browser.close()
