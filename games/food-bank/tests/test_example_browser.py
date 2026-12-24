"""The real page in headless Chromium: pack a box with clicks and keys, reload and find it again. Copy this file for a new browser test."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_cover_a_week_reload_and_it_is_still_covered(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector('[data-add="rice"]')
            page.get_by_test_id("food-bank-add-rice").click()
            assert "Rice × 1" in page.locator("#box-items").inner_text()
            page.keyboard.press("u")
            assert "Empty" in page.locator("#box-items").inner_text()
            for _ in range(3):
                page.get_by_test_id("food-bank-hint").click()
            page.get_by_test_id("food-bank-use").click()
            assert "at par" in page.get_by_test_id("food-bank-stamp").inner_text()
            assert page.locator("#stat-covered").inner_text() == "1/36"
            assert page.locator("#review-list li").count() == 3
            page.keyboard.press("2")
            assert "Haddad" in page.locator("#box-heading").text_content()
            page.keyboard.press("]")
            page.keyboard.press("c")
            page.reload()
            page.wait_for_function("document.querySelector('#stat-covered').textContent === '1/36'", timeout=90000)
            assert page.page_errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("width", [320, 360])
def test_no_sideways_scroll_and_big_buttons_on_a_narrow_screen(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 740)
        try:
            page.wait_for_selector('[data-add="rice"]')
            page.get_by_test_id("food-bank-add-rice").click()
            page.get_by_test_id("food-bank-hint").click()
            page.locator("#wall-toggle-button").click()
            page.locator("#book-toggle-button").click()
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            for selector in ('[data-add="beans"]', "#undo-button", '[data-take="rice"]', '[data-week="w02"]', '[data-day="3"]',
                             '[data-season="2"]', '[data-family="okafor"]'):
                box = page.locator(selector).first.bounding_box()
                assert box["height"] >= 43.5 and box["width"] >= 43.5, selector
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_save_widgets_path_round_trips_and_new_game_asks_before_emptying(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector('[data-add="rice"]')
            for _ in range(3):
                page.get_by_test_id("food-bank-hint").click()
            page.get_by_test_id("food-bank-use").click()
            # exactly what shared/save-widget.js does: get_state() out, load_state(toPy(...)) back in
            page.evaluate("""() => {
                const g = window.pyodide.globals;
                const proxy = g.get('get_state')();
                window.__save = JSON.stringify(proxy.toJs({ dict_converter: Object.fromEntries }));
                g.get('handle')(JSON.stringify({ action: 'reset' }));
                g.get('load_state')(window.pyodide.toPy(JSON.parse(window.__save)));
            }""")
            assert '"records"' in page.evaluate("window.__save")
            assert page.locator("#stat-covered").inner_text() == "1/36", "a loaded save redraws the page"
            page.goto(base + "index.html")
            page.locator('#opening-screen [data-action="new"]').click(timeout=90000)
            page.get_by_role("button", name="Skip, just play").click()
            page.locator("#confirm-dialog-overlay").get_by_role("button", name="Cancel").click()
            assert page.locator("#stat-covered").inner_text() == "1/36", "Cancel keeps the weeks"
            assert page.page_errors == []
        finally:
            browser.close()
