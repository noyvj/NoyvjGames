"""FY-D4 in a real browser: record a shift, copy its code, watch it, and keep the game untouched.
`pip install playwright && playwright install chromium`."""

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

from browser_helpers import open_game  # noqa: E402


def _play_a_shift(page):
    for _ in range(40):
        if page.evaluate("window.stationMedicView().shift.done"):
            return
        if page.locator("#hint-do-button").is_visible():
            page.click("#hint-do-button")
        else:
            page.click("#hint-button")
    raise AssertionError("the shift did not finish")


def test_record_copy_watch_and_a_code_for_a_later_chapter(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        seen = []
        page.on("request", lambda r: seen.append(r.url))
        _play_a_shift(page)
        page.click("#replay-toggle-button")
        page.click("#replay-make-button")
        code = page.input_value("#replay-code")
        assert code.startswith("REPLAY-STATIONMEDIC-")
        assert page.evaluate("window.NoyvjReplay.currentCode()") == code
        assert not any("replay.py" in url for url in seen)          # the replay engine waits until it is needed
        state = page.evaluate("JSON.stringify(window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries}))")
        page.click("#replay-load-button")
        page.wait_for_selector("#replay-stage", state="visible")
        page.click("#replay-next-button")
        assert "Step " in page.inner_text("#replay-step-text")
        page.locator("#replay-scrub").press("End")
        assert "Clean seal" in page.inner_text("#replay-step-text")
        assert page.evaluate("JSON.stringify(window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries}))") == state
        # a code for a shift in a chapter that is not on the page yet loads that chapter first
        other = page.evaluate("""window.NoyvjReplay.encode({v: 1, game: 'station-medic', seed: '6-1', mode: 'normal',
                                 inputs: [{action: 'borrow', item: 0}], result: null}, window.StationMedicReplay.SCHEMA)""")
        page.fill("#replay-code", other)
        page.click("#replay-load-button")
        page.wait_for_function("document.querySelector('#replay-title').textContent.startsWith('Shift 6-1')")
        assert any("cases_6.py" in url for url in seen)
        assert not page.page_errors, page.page_errors
        browser.close()


def test_the_panel_fits_a_phone_and_the_desktop_boot_has_the_window(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.click("#replay-toggle-button")
        assert page.is_disabled("#replay-this-button")
        for selector in ("#replay-this-button", "#replay-load-button", "#replay-code"):
            assert page.locator(selector).bounding_box()["height"] >= 44, selector
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.set_viewport_size({"width": 1440, "height": 900})
        page.goto(base + "pc.html#play")
        page.reload()
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        page.evaluate("document.getElementById('replay-toggle-button').click()")
        page.wait_for_selector("#replay-panel", state="visible")
        assert not page.page_errors, page.page_errors
        browser.close()
