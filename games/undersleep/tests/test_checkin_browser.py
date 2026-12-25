"""The check-in in the real page: hidden until turned on, kept on the device, and absent from every request, save and report."""

import json

import pytest
from browser_helpers import READY, open_game, run_day

playwright = pytest.importorskip("playwright.sync_api")

KEY = "undersleep_checkin_v1"
SECRET = "zebra-sentinel-9137"
MARKS = (SECRET, "03:17", "19:41")
OTHER_STORAGE = ("() => Object.keys(localStorage).filter(k => k !== '%s').map(k => k + '=' + localStorage.getItem(k)).join('\\n')"
                 " + Object.keys(sessionStorage).map(k => k + '=' + sessionStorage.getItem(k)).join('\\n') + document.cookie") % KEY


def watch(page):
    """Every request and console line from now on; the backend is answered here so a save really is sent."""
    seen, console = [], []

    def backend(route):
        seen.append(route.request.url + " " + (route.request.post_data or ""))
        route.fulfill(status=200, content_type="application/json", body='{"code": "ABCD-2345"}',
                      headers={"access-control-allow-origin": "*", "access-control-allow-headers": "*",
                               "access-control-allow-methods": "*"})

    page.context.route("**/*fastapicloud*/**", backend)
    page.context.on("request", lambda r: seen.append(r.url + " " + (r.post_data or "") + " " + json.dumps(r.headers)))
    page.on("console", lambda m: console.append(m.text))
    return seen, console


def turn_on(page):
    desktop = page.evaluate("document.documentElement.getAttribute('data-layout') === 'pc'")
    opener = '.pc-icon-button[aria-label="Settings"]' if desktop else "#settings-toggle-button"
    page.click(opener)
    page.check("#checkin-enable-checkbox")
    page.wait_for_selector("#checkin-scales button", state="attached")
    if desktop:
        page.keyboard.press("Escape")
        page.wait_for_selector("#settings-panel", state="hidden")
    else:
        page.click(opener)


def check_in(page, date=None):
    if date:
        page.fill("#checkin-date", date)
        page.dispatch_event("#checkin-date", "change")
    page.fill("#checkin-bed", "19:41")
    page.fill("#checkin-wake", "03:17")
    page.click('[data-key="ci-mood-2"]')
    if not page.locator("#checkin-note").is_visible():
        page.click("#checkin-more summary")
    page.fill("#checkin-note", SECRET)
    page.click("#checkin-save")
    assert "Saved on this device." in page.locator("#checkin-status").inner_text()


def finish_day(page):
    run_day(page)
    if page.locator("#pending-card").is_visible():
        page.click("#pending-choices button >> nth=0")
    page.click("#debrief-close")


def test_hidden_and_not_even_loaded_until_turned_on(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        try:
            seen, _ = watch(page)
            page.reload()
            page.wait_for_function(READY, timeout=90000)
            finish_day(page)
            assert not page.locator("#checkin-details").is_visible()
            assert not page.locator("#checkin-effects").is_visible()
            assert not page.locator("#checkin-enable-checkbox").is_checked()
            assert page.evaluate("localStorage.getItem('%s')" % KEY) is None
            assert not [s for s in seen if "checkin.py" in s]
            assert page.page_errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("width,height,name", [(360, 740, "index.html"), (1440, 900, "pc.html")])
def test_nothing_typed_in_the_check_in_leaves_its_own_key(base, width, height, name):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        try:
            seen, console = watch(page)
            if name == "pc.html":
                page.goto(base + name + "#play")
                page.wait_for_function(READY, timeout=90000)
            turn_on(page)
            for date in ("2026-12-21", "2026-12-22", "2026-12-23", None):
                check_in(page, date)
            page.check("#checkin-mirror")
            page.check("#checkin-rhythm")
            assert page.locator("#ring-holder .us-you-wake").count() == 1
            assert page.locator("#meters .us-you-extra").count() == 1
            assert "Rhythm from check-ins: +10" in page.locator("#checkin-effects").inner_text()
            assert page.locator("#who-portrait").get_attribute("data-you-mood") == "2"
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            finish_day(page)
            page.click("#save-widget .save-widget-toggle")
            page.click("#save-widget button:has-text('Save Progress')")
            page.wait_for_timeout(1500)
            assert [s for s in seen if "fastapicloud" in s and "intro_seen" in s or "runs" in s], "no save was sent"
            report = page.evaluate("JSON.stringify(window.NoyvjReport.payload({saveCode: true, browser: true, console: true, "
                                   "replay: true, account: true, note: ''}))")
            state = page.evaluate("(() => window.pyodide.runPython('import json; json.dumps(get_state())'))()")
            for mark in MARKS:
                assert not [s for s in seen if mark in s], mark
                assert not [c for c in console if mark in c], mark
                assert mark not in report and mark not in state, mark
                assert mark not in page.evaluate(OTHER_STORAGE), mark
                assert mark in page.evaluate("localStorage.getItem('%s')" % KEY), mark
            page.reload()
            page.wait_for_function(READY, timeout=90000)
            page.wait_for_selector("#ring-holder .us-you-wake", state="attached")
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_saved_game_is_the_same_with_and_without(base):
    states = []
    with playwright.sync_playwright() as p:
        for use in (False, True):
            browser, page = open_game(p, base, 1100, 800)
            try:
                if use:
                    turn_on(page)
                    for date in ("2026-12-21", "2026-12-22", None):
                        check_in(page, date)
                    page.check("#checkin-mirror")
                    page.check("#checkin-rhythm")
                for _ in range(3):
                    finish_day(page)
                states.append(json.loads(page.evaluate("localStorage.getItem('undersleep:state')")))
                assert page.page_errors == []
            finally:
                browser.close()
    assert states[0] == states[1]


def test_export_delete_import_pause_and_hide(base, tmp_path):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        try:
            turn_on(page)
            check_in(page)
            page.fill("#checkin-wake", "05:55")          # a switch must not wipe what is half typed
            page.check("#checkin-mirror")
            assert page.locator("#checkin-wake").input_value() == "05:55"
            with page.expect_download() as got:
                page.click("#checkin-export-json")
            path = tmp_path / "out.json"
            got.value.save_as(str(path))
            assert SECRET in path.read_text(encoding="utf-8")
            page.click("#checkin-delete-all")
            page.click("button:has-text('Delete them all')")
            assert SECRET not in page.evaluate("localStorage.getItem('%s')" % KEY)
            assert page.locator("#checkin-note").input_value() == ""
            page.set_input_files("#checkin-file", str(path))
            page.click("button:has-text('Bring them in')")
            assert page.locator("#checkin-note").input_value() == SECRET
            page.check("#checkin-pause")
            assert not page.locator("#checkin-save").is_visible()
            page.uncheck("#checkin-pause")
            page.click("#checkin-past summary")
            page.click("#checkin-list button:has-text('Delete')")
            page.click("button:has-text('Delete it')")
            assert "Saved check-ins (0)" in page.locator("#checkin-past-summary").inner_text()
            page.click("#settings-toggle-button")
            page.uncheck("#checkin-enable-checkbox")
            page.wait_for_selector("#checkin-details", state="hidden")
            assert page.page_errors == []
        finally:
            browser.close()
