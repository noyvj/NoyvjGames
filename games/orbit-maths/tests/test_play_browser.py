"""The real page: solve a sheet, reload and find it still ticked."""

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


def test_solve_a_sheet_and_reload(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.fill("#answer-input", "44")
        page.click("#check-button")
        assert "Not yet" in page.inner_text("#feedback")
        page.fill("#answer-input", "45")
        page.click("#check-button")
        page.wait_for_selector("#ticked-note:visible")
        assert page.inner_text("#stat-ticked") == "1"
        assert page.locator(".seg.lit").count() == 1
        page.reload()
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        page.wait_for_selector("#ticked-note:visible")
        assert page.inner_text("#stat-ticked") == "1" and not page.page_errors, page.page_errors
        page.set_viewport_size({"width": 320, "height": 700})
        assert page.evaluate("document.documentElement.scrollWidth <= 320"), "no sideways scroll at 320 pixels"
        browser.close()


def test_the_hint_ladder_notebook_and_fill_in(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 900, 900)
        for _ in range(3):
            page.click("#hint-button")
        page.click("#hint-fill")
        page.click("#check-button")
        page.wait_for_selector("#ticked-note:visible")
        page.click("#notebook-toggle-button")
        assert page.locator(".card.filled").count() == 1
        page.click('[data-sheet="o1"]')
        assert "circle" in page.inner_text("#sheet-reminders").lower()
        assert not page.page_errors, page.page_errors
        browser.close()


def test_practice_and_seed(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 900, 900)
        page.click('[data-practice="2"]')
        assert "Practice Pad" in page.inner_text("#sheet-label")
        page.click("#hint-button")
        page.click("#hint-button")
        page.click("#hint-button")
        page.click("#hint-fill")
        page.click("#check-button")
        page.wait_for_selector("#ticked-note:visible")
        assert page.inner_text("#stat-practice") == "1" and page.inner_text("#stat-ticked") == "0"
        page.click("#next-button")
        assert "sheet 2" in page.inner_text("#sheet-label")
        assert not page.page_errors, page.page_errors
        browser.close()


def test_launch_once_every_stage_is_lit(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 900, 900)
        assert page.locator("#launch-button").is_hidden()
        page.evaluate("""() => {
          const A = window.OrbitMathsApp, g = window.pyodide.globals;
          g.get('handle')(JSON.stringify({action: 'reset'}));
          window.pyodide.runPython(`
for s in catalog.ALL:
    handle(__import__('json').dumps({"action": "sheet", "id": s["id"]}))
    handle(__import__('json').dumps({"action": "answer", "option": catalog.winner(s)} if s["kind"] == "pick" else {"action": "answer", "text": s["answer"]}))
`);
          A.send({action: 'open'});
        }""")
        assert page.inner_text("#stat-stages") == "5"
        page.click("#launch-button")
        assert page.locator(".om-flame").count() == 1 and "again" in page.inner_text("#launch-button")
        assert not page.page_errors, page.page_errors
        browser.close()


def test_an_achievement_toast_the_panel_and_a_real_figures_sheet(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 900, 900)
        page.fill("#answer-input", "45")
        page.press("#answer-input", "Enter")
        page.wait_for_selector("#toast.on")
        assert "First Tick" in page.inner_text("#toast")
        assert "(1/14)" in page.inner_text("#achievements-toggle-button")
        page.click("#achievements-toggle-button")
        assert page.locator("#achievements-list li").count() == 14
        page.click('[data-sheet="r3"]')
        assert "NIST" in page.inner_text("#sheet-sources")
        page.locator("#calculator summary").click()
        page.fill("#calc-input", "384400 / 299792.458")
        page.press("#calc-input", "Enter")
        assert page.inner_text("#calc-output").startswith("= 1.28222")
        page.fill("#answer-input", "1.3")
        page.click("#check-button")
        page.wait_for_selector("#ticked-note:visible")
        page.set_viewport_size({"width": 320, "height": 700})
        assert page.evaluate("document.documentElement.scrollWidth <= 320")
        assert not page.page_errors, page.page_errors
        browser.close()


def test_the_desktop_page_plays_and_a_loaded_save_redraws(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 1366, 768)
        page.goto(base + "pc.html#play")
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        assert page.locator("#pc-side #list-panel").count() == 1 and page.locator("#pc-stage #sheet-panel").count() == 1
        page.fill("#answer-input", "45")
        page.press("#answer-input", "Enter")
        page.wait_for_selector("#ticked-note:visible")
        saved = page.evaluate("window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries})")
        assert saved["ticked"] == ["p1"] and saved["achievements_earned"] == ["first_tick"]
        page.evaluate("s => window.pyodide.globals.get('load_state')(window.pyodide.toPy(s))", {"ticked": ["p1", "p2"], "current": "p3"})
        page.wait_for_function("document.querySelector('#stat-ticked').textContent === '2'")
        assert "item 3 of 8" in page.inner_text("#sheet-label")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        assert not page.page_errors, page.page_errors
        browser.close()
