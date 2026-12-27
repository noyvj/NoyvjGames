"""The real page in headless Chromium: play a shift with keys and clicks, let the clock run out, check it stops when covered, reload."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")

KEYS = {"stores": "ArrowLeft", "lab": "ArrowDown", "airlock": "ArrowRight"}


def right(page):
    """The door the engine says is right for the parcel on the belt."""
    return page.evaluate("window.pyodide.runPython(\"import parcels; parcels.answer(game.shift['rules'], game.parcel)\")")


def speed(page, name):
    page.get_by_test_id("airlock-sorter-speed-" + name).click()


def test_a_practice_shift_by_keyboard_gives_a_patch_that_survives_a_reload(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#bins button", state="attached")
            speed(page, "practice")
            page.get_by_test_id("airlock-sorter-start").click()
            for _ in range(12):
                page.keyboard.press(KEYS[right(page)])
            assert page.locator("#summary-title").inner_text() == "Shift done: 12 of 12 sent the right way."
            assert page.locator("#stat-patches").inner_text() == "1/12"
            assert "Achievement unlocked" in page.locator("#toast").inner_text()
            page.reload()
            page.wait_for_function("document.querySelector('#stat-patches').textContent === '1/12'", timeout=90000)
            assert page.get_by_test_id("airlock-sorter-speed-practice").get_attribute("aria-pressed") == "true"
            assert "unlocked" not in page.locator("#toast").inner_text()
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_clock_runs_out_gently_and_stops_when_covered(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#bins button", state="attached")
            speed(page, "faster")
            page.get_by_test_id("airlock-sorter-start").click()
            assert page.locator("#parcel").is_hidden(), "nothing is shown until the player starts the clock"
            page.keyboard.press("ArrowLeft")
            assert page.locator("#run-count").inner_text().startswith("Parcel 1 ")
            page.get_by_test_id("airlock-sorter-go").click()
            page.wait_for_timeout(300)
            page.locator("#settings-toggle-button").click()
            page.wait_for_function("document.querySelector('#clock-text').textContent === 'Paused'")
            page.wait_for_timeout(5200)
            assert page.locator("#run-count").inner_text().startswith("Parcel 1 "), "a covered airlock never runs out"
            page.locator("#settings-toggle-button").click()
            page.wait_for_timeout(300)
            assert page.locator("#clock-text").inner_text() == "Paused", "it waits for Resume"
            page.keyboard.press("ArrowLeft")
            assert page.locator("#run-count").inner_text().startswith("Parcel 1 "), "no sending while paused"
            page.keyboard.press("p")
            page.wait_for_function("document.querySelector('#feedback').textContent.includes('cycled first')", timeout=12000)
            assert page.locator("#go-button").inner_text() == "Next parcel"
            assert page.evaluate("document.activeElement.id") in ("go-button", "dock-panel", "")
            page.locator("#go-button").click()
            assert page.locator("#parcel").is_visible()
            page.get_by_test_id("airlock-sorter-hint").click()
            assert page.locator("#clock-text").inner_text() == "Stopped"
            assert page.page_errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("width", [320, 390])
def test_no_sideways_scroll_and_big_doors_on_a_narrow_screen(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 640)
        try:
            page.wait_for_selector("#bins button", state="attached")
            speed(page, "practice")
            page.get_by_test_id("airlock-sorter-shift-n3").click()
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            doors = [page.get_by_test_id("airlock-sorter-bin-" + b).bounding_box() for b in ("stores", "lab", "airlock")]
            for box in doors:
                assert box["height"] >= 60 and box["width"] >= 80 and box["y"] + box["height"] <= 640 - 50, "doors on screen, above the ad bar"
            page.get_by_test_id("airlock-sorter-bin-" + right(page)).click()
            after = page.get_by_test_id("airlock-sorter-bin-stores").bounding_box()
            assert abs(after["y"] - doors[0]["y"]) < 2, "the doors do not move under a finger"
            assert page.page_errors == []
        finally:
            browser.close()


def test_new_game_asks_before_emptying_and_a_loaded_save_redraws(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#bins button", state="attached")
            speed(page, "practice")
            page.get_by_test_id("airlock-sorter-start").click()
            page.keyboard.press(KEYS[right(page)])
            # exactly what shared/save-widget.js does: get_state() out, load_state(toPy(...)) back in
            page.evaluate("""() => {
                const g = window.pyodide.globals;
                const proxy = g.get('get_state')();
                window.__save = JSON.stringify(proxy.toJs({ dict_converter: Object.fromEntries }));
                g.get('handle')(JSON.stringify({ action: 'reset' }));
                g.get('load_state')(window.pyodide.toPy(JSON.parse(window.__save)));
            }""")
            assert page.locator("#stat-sorted").inner_text() == "1"
            assert page.locator("#run-count").inner_text().startswith("Parcel 2 ")
            page.goto(base + "index.html")
            page.locator('#opening-screen [data-action="new"]').click(timeout=90000)
            page.get_by_role("button", name="Skip, just play").click()
            page.locator("#confirm-dialog-overlay").get_by_role("button", name="Cancel").click()
            assert page.locator("#stat-sorted").inner_text() == "1", "Cancel keeps the game"
            assert page.page_errors == []
        finally:
            browser.close()
