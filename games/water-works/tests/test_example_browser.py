"""The real page in headless Chromium: build a plan with clicks and keys, reload and find it again. Copy this file for a new browser test."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_settle_a_valley_reload_and_it_is_still_settled(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector('[data-buy="a"]')
            page.get_by_test_id("water-works-buy-a").click()
            page.get_by_test_id("water-works-buy-filter").click()
            assert "Fair share" in page.get_by_test_id("water-works-stamp").inner_text()
            assert page.locator("#stat-settled").inner_text() == "1/36"
            slider = page.locator('[data-slider="a"]')
            slider.focus()
            page.keyboard.press("ArrowLeft")
            assert slider.input_value() == "40"
            page.keyboard.press("Tab")
            page.keyboard.press("y")
            assert page.locator("#year-dry-button").get_attribute("aria-pressed") == "true"
            page.keyboard.press("3")          # the third item in the Works list is the filter: take it out
            assert "Not settled" in page.get_by_test_id("water-works-stamp").inner_text()
            page.keyboard.press("u")
            page.reload()
            page.wait_for_function("document.querySelector('#stat-settled').textContent === '1/36'", timeout=90000)
            assert page.locator('[data-slider="a"]').input_value() == "40"
            assert page.page_errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("width", [320, 360])
def test_no_sideways_scroll_and_big_buttons_on_a_narrow_screen(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 740)
        try:
            page.wait_for_selector('[data-buy="a"]')
            page.get_by_test_id("water-works-buy-a").click()
            page.get_by_test_id("water-works-hint").click()
            page.locator("#atlas-toggle-button").click()
            page.locator("#book-toggle-button").click()
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            for selector in ('[data-buy="a"]', "#undo-button", '[data-slider="a"]', '[data-valley="v02"]'):
                assert page.locator(selector).bounding_box()["height"] >= 43.5, selector
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_save_widgets_path_round_trips_and_new_game_asks_before_emptying(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector('[data-buy="a"]')
            page.get_by_test_id("water-works-buy-a").click()
            page.get_by_test_id("water-works-buy-filter").click()
            # exactly what shared/save-widget.js does: get_state() out, load_state(toPy(...)) back in
            page.evaluate("""() => {
                const g = window.pyodide.globals;
                const proxy = g.get('get_state')();
                window.__save = JSON.stringify(proxy.toJs({ dict_converter: Object.fromEntries }));
                g.get('handle')(JSON.stringify({ action: 'reset' }));
                g.get('load_state')(window.pyodide.toPy(JSON.parse(window.__save)));
            }""")
            assert '"records"' in page.evaluate("window.__save")
            assert page.locator("#stat-settled").inner_text() == "1/36", "a loaded save redraws the page"
            page.goto(base + "index.html")
            page.locator('#opening-screen [data-action="new"]').click(timeout=90000)
            page.get_by_role("button", name="Skip, just play").click()
            page.locator("#confirm-dialog-overlay").get_by_role("button", name="Cancel").click()
            assert page.locator("#stat-settled").inner_text() == "1/36", "Cancel keeps the valleys"
            assert page.page_errors == []
        finally:
            browser.close()
