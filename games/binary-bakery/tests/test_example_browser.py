"""The real page in headless Chromium: serve a slip with the mouse and the keys, save locally, reload and find it again."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_serve_a_slip_reload_and_it_is_still_served(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#rows .switch")
            page.get_by_role("button", name="2 tray, Off").click()
            page.get_by_test_id("binary-bakery-ring").click()
            assert page.locator("#thanks-card").is_visible()
            assert page.locator("#stat-served").inner_text().startswith("1/")
            page.get_by_test_id("binary-bakery-next").click()
            page.keyboard.press("1")
            page.keyboard.press("3")          # a2 is "Make 5": the 1 tray and the 4 tray
            page.keyboard.press("b")
            assert page.locator("#stat-served").inner_text().startswith("2/")
            page.reload()
            page.wait_for_function("document.querySelector('#stat-served').textContent.startsWith('2/')", timeout=90000)
            assert page.page_errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("width", [320, 390])
def test_no_sideways_scroll_and_big_switches_on_a_narrow_screen(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 700)
        try:
            page.wait_for_selector("#rows .switch")
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            page.locator('[data-chapter="2"]').click()
            page.locator('[data-slip="b1"]').click()
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            box = page.locator("#rows .switch").first.bounding_box()
            assert box["height"] >= 44 and box["width"] >= 40
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_save_widgets_path_round_trips_and_new_game_asks_before_emptying(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#rows .switch")
            page.get_by_role("button", name="2 tray, Off").click()
            page.get_by_test_id("binary-bakery-ring").click()
            # exactly what shared/save-widget.js does: get_state() out, load_state(toPy(...)) back in
            page.evaluate("""() => {
                const g = window.pyodide.globals;
                const proxy = g.get('get_state')();
                window.__save = JSON.stringify(proxy.toJs({ dict_converter: Object.fromEntries }));
                g.get('handle')(JSON.stringify({ action: 'reset' }));
                g.get('load_state')(window.pyodide.toPy(JSON.parse(window.__save)));
            }""")
            assert '"served":["a1"]' in page.evaluate("window.__save")
            assert page.locator("#stat-served").inner_text() == "1/42", "a loaded save redraws the page"
            page.goto(base + "index.html")
            page.locator('#opening-screen [data-action="new"]').click(timeout=90000)
            page.get_by_role("button", name="Skip, just play").click()
            page.locator("#confirm-dialog-overlay").get_by_role("button", name="Cancel").click()
            assert page.locator("#stat-served").inner_text() == "1/42", "Cancel keeps the bakery"
            assert page.page_errors == []
        finally:
            browser.close()
