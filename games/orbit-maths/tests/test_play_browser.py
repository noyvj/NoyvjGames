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
