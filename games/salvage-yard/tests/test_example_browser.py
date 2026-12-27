"""The real page in headless Chromium: restore a machine by keyboard and clicks, reload, a narrow screen, a loaded save and New Game."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def py(page, code):
    return page.evaluate("code => window.pyodide.runPython(code)", code)


def next_item(page):
    """(index, key) of the first unsorted pile part and the key that sorts it correctly."""
    index = py(page, "next(i for i in range(len(game.job['pile'])) if i not in game.run['sorted'])")
    return index, "k" if py(page, "bool(game.job['pile'][%d]['part'])" % index) else "s"


def next_part(page):
    py(page, "import solver")
    return py(page, "solver.moves(game.run['fitted'], game.job['needs'], game.job['follow'])[0]")


def sort_by_keyboard(page):
    page.locator("#pile-list button").first.focus()
    while py(page, "game.phase") == "sort":
        index, key = next_item(page)
        focused = page.evaluate("Number(document.activeElement.closest('[data-item]').dataset.item)")
        assert focused == index, "focus moves to the next pile part"
        page.keyboard.press(key)


def test_a_machine_restored_by_keyboard_survives_a_reload(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#board button")
            page.get_by_test_id("salvage-yard-start").click()
            page.wait_for_selector("#pile-list button")
            sort_by_keyboard(page)
            assert page.locator("#tray-box").is_visible() and page.locator("#drawing svg.machine").is_visible()
            while page.locator("#bench-done").is_hidden():
                page.get_by_test_id("salvage-yard-fit-" + next_part(page)).focus()
                page.keyboard.press("Enter")
            assert page.locator("#done-title").inner_text() == "Desk lamp is whole again."
            assert "Proofing" in page.locator("#done-log-text").inner_text()
            assert page.locator("#stat-shelf").inner_text() == "1/30"
            assert "Achievement unlocked" in page.locator("#toast").inner_text()
            page.reload()
            page.wait_for_function("document.querySelector('#stat-shelf').textContent === '1/30'", timeout=90000)
            page.locator("#shelf-toggle-button").click()
            assert page.locator("#shelf-list .shelf-card").count() == 1
            page.locator("#logbook-toggle-button").click()
            assert page.locator("#logbook-list li").count() == 1
            page.locator("#catalogue-toggle-button").click()
            assert page.locator("#catalogue-list .catalogue-card.seen").count() == 6
            assert page.page_errors == []
        finally:
            browser.close()


def test_a_refused_move_says_why_and_undo_and_hints_work(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#board button")
            page.get_by_test_id("salvage-yard-job-c3-1").click()
            index, key = next_item(page)
            page.get_by_test_id("salvage-yard-%s-%d" % ("scrap" if key == "k" else "keep", index)).click()
            assert page.locator("#feedback").get_attribute("class") == "feedback wrong"
            assert "slot" in page.locator("#feedback").inner_text()
            while py(page, "game.phase") == "sort":
                index, key = next_item(page)
                page.get_by_test_id("salvage-yard-%s-%d" % ("keep" if key == "k" else "scrap", index)).click()
            page.get_by_test_id("salvage-yard-fit-eye").click()
            assert "nothing to fix to" in page.locator("#feedback").inner_text()
            page.get_by_test_id("salvage-yard-fit-frame").click()
            assert page.locator("#drawing [data-part='frame']").get_attribute("class") == "part in newest"
            page.keyboard.press("u")
            assert page.locator("#run-phase").inner_text().endswith("(0 of 7 in).")
            page.get_by_test_id("salvage-yard-hint").click()
            assert "repair sheet" in page.locator("#hint-text").inner_text() or "under it" in page.locator("#hint-text").inner_text()
            page.keyboard.press("h")
            page.keyboard.press("h")
            assert page.locator("#run-phase").inner_text().endswith("(1 of 7 in).")
            page.get_by_test_id("salvage-yard-job-c1-2").click()
            page.locator("#confirm-dialog-overlay").get_by_role("button", name="Cancel").click()
            assert page.locator("#run-title").inner_text().startswith("Story reader")
            page.get_by_test_id("salvage-yard-level-hard").click()
            assert page.locator("#drawing .slot").count() == 0
            assert page.page_errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("width", [320, 360])
def test_no_sideways_scroll_on_a_narrow_screen(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 700)
        try:
            page.wait_for_selector("#board button")
            page.get_by_test_id("salvage-yard-job-c5-4").click()
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            assert page.locator("#slot-list li").count() == 11
            box = page.locator("#pile-list button").first.bounding_box()
            assert box["height"] >= 44 and box["width"] >= 44
            for name in ("shelf", "catalogue", "achievements", "settings"):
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
            page.get_by_test_id("salvage-yard-start").click()
            index, key = next_item(page)
            page.get_by_test_id("salvage-yard-%s-%d" % ("keep" if key == "k" else "scrap", index)).click()
            left = page.locator("#pile-list [data-item]").count()
            # exactly what shared/save-widget.js does: get_state() out, load_state(toPy(...)) back in
            page.evaluate("""() => {
                const g = window.pyodide.globals;
                const proxy = g.get('get_state')();
                window.__save = JSON.stringify(proxy.toJs({ dict_converter: Object.fromEntries }));
                g.get('handle')(JSON.stringify({ action: 'reset' }));
                g.get('load_state')(window.pyodide.toPy(JSON.parse(window.__save)));
            }""")
            assert page.locator("#pile-list [data-item]").count() == left
            page.goto(base + "index.html")
            page.locator('#opening-screen [data-action="new"]').click(timeout=90000)
            page.get_by_role("button", name="Skip, just play").click()
            page.locator("#confirm-dialog-overlay").get_by_role("button", name="Cancel").click()
            assert page.locator("#pile-list [data-item]").count() == left, "Cancel keeps the game"
            assert page.page_errors == []
        finally:
            browser.close()
