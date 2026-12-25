"""The real page in headless Chromium: set objects with clicks and keys, reload and find them again. Copy this file for a new browser test."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")

LAMP = "[data-testid='space-museum-lamp']"


def put(page, oid, slot):
    page.locator('#tray-list [data-object="%s"]' % oid).click()
    page.locator('#room-holder [data-slot="%s"]' % slot).click()


def test_light_a_lamp_reload_and_it_is_still_lit(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector('#tray-list [data-object="m.s01"]')
            put(page, "m.s01", 1)
            put(page, "m.s02", 2)
            page.locator('#tray-list [data-object="m.s07"]').focus()
            page.keyboard.press("Enter")
            page.locator('#room-holder [data-slot="3"]').focus()
            page.keyboard.press("Enter")
            assert page.locator(LAMP).inner_text() == "Lamp lit."
            page.keyboard.press("Delete")
            assert "Blue Shell" not in page.locator("#slot-list").inner_text()
            assert page.locator(LAMP).inner_text() == "Lamp lit.", "a lamp once lit stays lit"
            page.reload()
            page.wait_for_function("document.querySelector('#slot-list').textContent.indexOf('Felt Slipper') !== -1", timeout=90000)
            assert page.locator(LAMP).inner_text() == "Lamp lit."
            assert page.page_errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("width", [320, 360])
def test_no_sideways_scroll_and_big_targets_on_a_narrow_screen(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 740)
        try:
            page.wait_for_selector('#tray-list [data-object="m.s01"]')
            put(page, "m.s01", 1)
            page.locator('#tray-list [data-object="m.s02"]').click()
            page.get_by_test_id("space-museum-place").click()
            assert "Muffled Bell" in page.locator("#slot-list").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            for selector in ('#tray-list [data-object="m.s03"]', "#prev-button", "#filter-theme", '[data-room="r02"]'):
                assert page.locator(selector).bounding_box()["height"] >= 43.5, selector
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_save_widgets_path_round_trips(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector('#tray-list [data-object="m.s01"]')
            put(page, "m.s01", 1)
            # exactly what shared/save-widget.js does: get_state() out, load_state(toPy(...)) back in
            page.evaluate("""() => {
                const g = window.pyodide.globals;
                const proxy = g.get('get_state')();
                window.__save = JSON.stringify(proxy.toJs({ dict_converter: Object.fromEntries }));
                g.get('handle')(JSON.stringify({ action: 'reset' }));
                g.get('load_state')(window.pyodide.toPy(JSON.parse(window.__save)));
            }""")
            assert '"layout"' in page.evaluate("window.__save")
            assert "Felt Slipper" in page.locator("#slot-list").inner_text(), "a loaded save redraws the page"
            assert page.page_errors == []
        finally:
            browser.close()
