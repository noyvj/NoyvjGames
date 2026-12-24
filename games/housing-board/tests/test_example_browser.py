"""The real page in headless Chromium: place households with clicks and keys, reload and find them again. Copy this file for a new browser test."""

import pytest
import rounds
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")

ROUND = rounds.BY_ID["r01"]
LETTERS = {h["id"]: "ABCDE"[i] for i, h in enumerate(ROUND["homes"])}
NUMBERS = {h["id"]: str(i + 1) for i, h in enumerate(ROUND["households"])}


def test_settle_a_round_with_keys_reload_and_it_is_still_settled(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("[data-choose]")
            for home, who in ROUND["best"].items():
                page.keyboard.press(NUMBERS[who])
                page.keyboard.press(LETTERS[home].lower())
            assert "Not settled" not in page.get_by_test_id("housing-board-stamp").inner_text()
            assert page.locator("#stat-settled").inner_text() == "1/30"
            page.keyboard.press("u")
            assert "Not settled" in page.get_by_test_id("housing-board-stamp").inner_text()
            page.reload()
            page.wait_for_function("document.querySelector('#stat-settled') && document.querySelector('#stat-settled').textContent === '1/30'",
                                   timeout=90000)
            assert page.page_errors == []
        finally:
            browser.close()


def test_a_card_can_be_dragged_onto_a_home(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.set_viewport_size({"width": 1280, "height": 2000})        # so both ends of the drag are on screen
            page.wait_for_selector("[data-choose]")
            home, who = next(iter(ROUND["best"].items()))
            page.drag_and_drop('[data-household="%s"]' % who, '[data-home="%s"]' % home)
            assert page.get_by_test_id("housing-board-take-" + LETTERS[home]).is_visible()
            assert page.page_errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("width", [320, 360])
def test_no_sideways_scroll_and_big_buttons_on_a_narrow_screen(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 740)
        try:
            page.wait_for_selector("[data-choose]")
            who = ROUND["households"][0]["id"]
            page.get_by_test_id("housing-board-choose-" + who).click()
            assert page.locator("#place-bar").is_visible(), "a chosen household can be placed without scrolling back"
            assert page.locator("#place-buttons button").first.bounding_box()["height"] >= 43.5
            page.get_by_test_id("housing-board-hint").click()
            page.locator("#casebook-toggle-button").click()
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            for selector in ('[data-choose="%s"]' % who, "#undo-button", "[data-put]", '[data-round="r02"]', "[data-rule]"):
                assert page.locator(selector).first.bounding_box()["height"] >= 43.5, selector
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_save_widgets_path_round_trips_and_new_game_asks_before_emptying(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("[data-choose]")
            for home, who in ROUND["best"].items():
                page.get_by_test_id("housing-board-choose-" + who).click()
                page.get_by_test_id("housing-board-put-" + LETTERS[home]).click()
            # exactly what shared/save-widget.js does: get_state() out, load_state(toPy(...)) back in
            page.evaluate("""() => {
                const g = window.pyodide.globals;
                const proxy = g.get('get_state')();
                window.__save = JSON.stringify(proxy.toJs({ dict_converter: Object.fromEntries }));
                g.get('handle')(JSON.stringify({ action: 'reset' }));
                g.get('load_state')(window.pyodide.toPy(JSON.parse(window.__save)));
            }""")
            assert '"records"' in page.evaluate("window.__save")
            assert page.locator("#stat-settled").inner_text() == "1/30", "a loaded save redraws the page"
            page.goto(base + "index.html")
            page.locator('#opening-screen [data-action="new"]').click(timeout=90000)
            page.get_by_role("button", name="Skip, just play").click()
            page.locator("#confirm-dialog-overlay").get_by_role("button", name="Cancel").click()
            assert page.locator("#stat-settled").inner_text() == "1/30", "Cancel keeps the files"
            assert page.page_errors == []
        finally:
            browser.close()
