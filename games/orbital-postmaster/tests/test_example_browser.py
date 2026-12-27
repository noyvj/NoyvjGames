"""The real page in headless Chromium: plan and launch by taps and keys, a failed run re-routed, reload, narrow screens, a loaded save, New Game."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def py(page, code):
    return page.evaluate("code => window.pyodide.runPython(code)", code)


def ref(page, rid):
    """The stored plan of a round, as [[station, [parcels]], ...]."""
    import json
    return json.loads(py(page, "import json, state\njson.dumps(state.round_for(%r)['ref'])" % rid))


def enter(page, stops):
    for index, (station, loads) in enumerate(stops):
        if index:
            page.get_by_test_id("orbital-postmaster-go-%s" % station).click()
        for pid in loads:
            page.get_by_test_id("orbital-postmaster-load-%d-%d" % (index, pid)).click()


def test_a_round_delivered_by_taps_survives_a_reload(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#board button")
            page.get_by_test_id("orbital-postmaster-start").click()
            enter(page, ref(page, "r1-1"))
            page.get_by_test_id("orbital-postmaster-launch").click()
            assert page.locator("#replay-map svg").count() == 1 and page.locator("#desk-done").is_hidden()
            page.get_by_test_id("orbital-postmaster-replay-skip").click()
            assert page.locator("#report-title").inner_text() == "Everything delivered."
            page.get_by_test_id("orbital-postmaster-replay-close").click()
            assert page.locator("#done-title").inner_text() == "Delivered: First bag of the morning"
            assert page.locator("#done-postmark svg.postmark").count() == 1
            assert page.locator("#stat-delivered").inner_text() == "1/36"
            assert "Achievement unlocked" in page.locator("#toast").inner_text()
            page.reload()
            page.wait_for_function("document.querySelector('#stat-delivered').textContent === '1/36'", timeout=90000)
            page.locator("#album-toggle-button").click()
            assert page.locator("#album-list .stamp-card.got").count() == 1
            assert page.page_errors == []
        finally:
            browser.close()


def test_a_failed_run_is_replayed_and_re_routed(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#board button")
            page.get_by_test_id("orbital-postmaster-round-r1-4").click()
            page.keyboard.press("1")
            page.keyboard.press("1")
            assert page.locator("#stop-list .stop").count() == 3
            page.keyboard.press("l")
            page.keyboard.press("ArrowRight")
            page.keyboard.press("ArrowRight")
            assert page.locator("#report-title").inner_text() == "Not everything arrived."
            assert "never left" in page.locator("#report-list").inner_text()
            page.keyboard.press("ArrowLeft")
            page.get_by_test_id("orbital-postmaster-reroute").click()
            assert page.locator("#stop-list .stop").count() == 2 and page.locator("#desk-replay").is_hidden()
            page.get_by_test_id("orbital-postmaster-hint").click()
            assert page.locator("#hint-text").is_visible()
            page.get_by_test_id("orbital-postmaster-round-r1-1").click()
            page.locator("#confirm-dialog-overlay").get_by_role("button", name="Cancel").click()
            assert page.locator("#run-title").inner_text().endswith("Fill her up")
            for _ in range(60):
                page.get_by_test_id("orbital-postmaster-hint").click()
                if "Press Launch" in page.locator("#hint-text").inner_text():
                    break
            page.get_by_test_id("orbital-postmaster-launch").click()
            page.get_by_test_id("orbital-postmaster-replay-play").click()
            page.wait_for_selector("#replay-report", state="visible", timeout=30000)
            assert page.locator("#report-title").inner_text() == "Everything delivered."
            assert page.page_errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("width", [320, 360])
def test_no_sideways_scroll_on_a_narrow_screen(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 700)
        try:
            page.wait_for_selector("#board button")
            page.get_by_test_id("orbital-postmaster-round-r6-6").click()
            page.locator("#map [data-station].reach").first.click()
            assert page.locator("#stop-list .stop").count() == 2
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            assert page.locator("#map .station .dock").first.bounding_box()["width"] >= 28
            page.get_by_test_id("orbital-postmaster-launch").click()
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            page.get_by_test_id("orbital-postmaster-replay-close").click()
            for name in ("album", "register", "achievements", "settings"):
                page.locator("#%s-toggle-button" % name).click()
                assert page.evaluate("document.documentElement.scrollWidth") <= width, name
            assert page.page_errors == []
        finally:
            browser.close()


def test_new_game_asks_before_emptying_and_a_loaded_save_redraws(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#board button")
            page.get_by_test_id("orbital-postmaster-start").click()
            page.keyboard.press("1")
            # exactly what shared/save-widget.js does: get_state() out, load_state(toPy(...)) back in
            page.evaluate("""() => {
                const g = window.pyodide.globals;
                const proxy = g.get('get_state')();
                window.__save = JSON.stringify(proxy.toJs({ dict_converter: Object.fromEntries }));
                g.get('handle')(JSON.stringify({ action: 'reset' }));
                g.get('load_state')(window.pyodide.toPy(JSON.parse(window.__save)));
            }""")
            assert page.locator("#stop-list .stop").count() == 2
            page.goto(base + "index.html")
            page.locator('#opening-screen [data-action="new"]').click(timeout=90000)
            page.get_by_role("button", name="Skip, just play").click()
            page.locator("#confirm-dialog-overlay").get_by_role("button", name="Cancel").click()
            assert page.locator("#stop-list .stop").count() == 2, "Cancel keeps the game"
            assert page.page_errors == []
        finally:
            browser.close()
