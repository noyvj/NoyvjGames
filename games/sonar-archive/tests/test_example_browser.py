"""The real page in headless Chromium: file a chart by keyboard and clicks, reload, a narrow screen, a loaded save and New Game."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def py(page, code):
    return page.evaluate("code => window.pyodide.runPython(code)", code)


def contacts(page):
    """The contact squares not yet marked."""
    text = py(page, "import logic\n','.join(str(c) for c in logic.bits(game.chart['solution'] & ~game.run['echo']))")
    return [int(c) for c in text.split(",") if c]


def focused(page):
    return page.evaluate("document.activeElement.getAttribute('data-cell')")


def walk_to(page, cell, n):
    """Arrow keys from the focused square to another one."""
    at = int(focused(page))
    for _ in range(abs(cell % n - at % n)):
        page.keyboard.press("ArrowRight" if cell % n > at % n else "ArrowLeft")
    for _ in range(abs(cell // n - at // n)):
        page.keyboard.press("ArrowDown" if cell // n > at // n else "ArrowUp")
    assert focused(page) == str(cell)


def test_a_chart_filed_by_keyboard_survives_a_reload(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#board button")
            page.get_by_test_id("sonar-archive-start").click()
            page.wait_for_selector("#sea [data-cell]")
            for cell in contacts(page):
                walk_to(page, cell, 6)
                page.keyboard.press("c")
            page.wait_for_selector("#done-found li")
            assert page.locator("#done-title").inner_text() == "Chart filed: Below the harbour steps"
            assert page.locator("#done-found li").count() == 2 and page.locator("#done-map svg.sea-map").count() == 1
            assert page.locator("#stat-charts").inner_text() == "1/36" and page.locator("#stat-entries").inner_text() == "2/36"
            assert "Achievement unlocked" in page.locator("#toast").inner_text()
            page.reload()
            page.wait_for_function("document.querySelector('#stat-charts').textContent === '1/36'", timeout=90000)
            page.locator("#catalogue-toggle-button").click()
            assert page.locator("#catalogue-list .catalogue-card.seen").count() == 2
            assert page.page_errors == []
        finally:
            browser.close()


def test_instruments_tools_checks_and_suggestions(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#board button")
            page.get_by_test_id("sonar-archive-chart-c3-1").click()
            line = page.locator("#sea button.head.line").first
            line.click()
            assert line.locator(".head-value").inner_text().isdigit()
            page.locator("#sea .cell.buoy").first.click()
            assert "steps away" in page.locator("#feedback").inner_text() or "step away" in page.locator("#feedback").inner_text()
            water = int(py(page, "str(next(c for c in range(49) if not (game.chart['solution'] | game.chart['buoys']) >> c & 1))"))
            page.get_by_test_id("sonar-archive-tool-echo").click()
            page.get_by_test_id("sonar-archive-cell-%d" % water).click()
            page.get_by_test_id("sonar-archive-check").click()
            assert page.locator("#feedback").get_attribute("class") == "feedback wrong"
            assert page.get_by_test_id("sonar-archive-cell-%d" % water).inner_text() == "✕"
            page.get_by_test_id("sonar-archive-hint").click()
            assert "cannot be right" in page.locator("#hint-text").inner_text()
            page.get_by_test_id("sonar-archive-hint").click()
            page.get_by_test_id("sonar-archive-hint").click()
            assert page.get_by_test_id("sonar-archive-cell-%d" % water).inner_text() == ""
            page.get_by_test_id("sonar-archive-chart-c1-2").click()
            page.locator("#confirm-dialog-overlay").get_by_role("button", name="Cancel").click()
            assert page.locator("#run-title").inner_text().startswith("First drop")
            for _ in range(300):
                if page.locator("#table-done").is_visible():
                    break
                page.get_by_test_id("sonar-archive-hint").click()
            assert page.locator("#table-done").is_visible(), "suggestions alone finish a chart"
            assert page.page_errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("width", [320, 360])
def test_no_sideways_scroll_on_a_narrow_screen(base, width):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, 700)
        try:
            page.wait_for_selector("#board button")
            page.get_by_test_id("sonar-archive-chart-c6-1").click()
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            assert page.locator("#sea [data-cell]").count() == 64
            box = page.locator("#sea [data-cell]").first.bounding_box()
            assert box["width"] >= 28 and abs(box["width"] - box["height"]) < 1
            page.get_by_test_id("sonar-archive-send-all").click()
            for name in ("catalogue", "achievements", "settings"):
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
            page.get_by_test_id("sonar-archive-start").click()
            page.get_by_test_id("sonar-archive-cell-%d" % contacts(page)[0]).click()
            # exactly what shared/save-widget.js does: get_state() out, load_state(toPy(...)) back in
            page.evaluate("""() => {
                const g = window.pyodide.globals;
                const proxy = g.get('get_state')();
                window.__save = JSON.stringify(proxy.toJs({ dict_converter: Object.fromEntries }));
                g.get('handle')(JSON.stringify({ action: 'reset' }));
                g.get('load_state')(window.pyodide.toPy(JSON.parse(window.__save)));
            }""")
            assert page.locator("#sea .cell.echo").count() == 1
            page.goto(base + "index.html")
            page.locator('#opening-screen [data-action="new"]').click(timeout=90000)
            page.get_by_role("button", name="Skip, just play").click()
            page.locator("#confirm-dialog-overlay").get_by_role("button", name="Cancel").click()
            assert page.locator("#sea .cell.echo").count() == 1, "Cancel keeps the game"
            assert page.page_errors == []
        finally:
            browser.close()
