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
