"""A working example of a browser test: restore a memory with the mouse and the keys, save locally, reload and find it again.
Copy this file for a new one (see browser_helpers.py)."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def answer(page):
    return page.evaluate("(() => { const a = window.MemoryArchivistApp; for (let i = 0; i < 3; i++) a.send({action: 'hint'});"
                         " return a.view.memory.hint.answer; })()")


def test_restore_a_memory_reload_and_it_is_still_restored(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#tray .scrap")
            # read the order off the engine, then play it: a button, a number key, a drag and a pick-up
            order = page.evaluate("window.pyodide.runPython('memory_of(\"k1\").solution').toJs()")
            page.locator('#tray [data-scrap="%d"] [data-act="add"]' % order[0]).click()
            tray = page.evaluate("window.MemoryArchivistApp.view.memory.tray.map(s => s.key)")
            page.keyboard.press(str(tray.index(order[1]) + 1))
            page.drag_and_drop('#tray [data-scrap="%d"]' % order[2], '#strip [data-drop="2"]')
            page.locator('#tray [data-scrap="%d"] .scrap-text' % order[3]).click()
            page.locator('#strip [data-act="slot"][data-slot="3"]').click()
            page.locator('#tray [data-scrap="%d"]' % order[4]).focus()
            page.keyboard.press("Enter")
            assert page.locator("#playback").is_visible()
            assert page.locator("#stat-restored").inner_text() == "1/40"
            page.reload()
            page.wait_for_function("document.querySelector('#stat-restored').textContent === '1/40'", timeout=90000)
            assert page.locator("#playback-text").inner_text().startswith("Bram made")
            assert page.page_errors == []
        finally:
            browser.close()
