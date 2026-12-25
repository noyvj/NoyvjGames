"""LZ-4: the District Planner is a content pack and the phone view is only fetched on a narrow screen."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

PLANNER_OPEN = "!!document.querySelector(\"[data-act='district:cell:0,0']\")"


def _record_requests(page):
    seen = []
    page.on("request", lambda request: seen.append(request.url.split("?")[0].rsplit("/", 1)[-1]))
    return seen


def test_a_missing_pack_closes_the_planner_and_a_later_try_loads_it_once(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        seen = _record_requests(page)
        before = page.evaluate("window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries}).funds")
        page.route("**/drift_district.py", lambda route: route.fulfill(status=404, body="no"))
        page.click("#district-toggle-button", force=True)
        page.wait_for_selector(".noyvj-pack-close")
        assert "not found" in page.inner_text("#noyvj-pack-card")
        page.click(".noyvj-pack-close")
        page.wait_for_function("document.getElementById('district-panel').hidden")
        page.unroute("**/drift_district.py")
        del seen[:]
        page.evaluate("for (let i = 0; i < 3; i++) document.getElementById('district-toggle-button').click()")
        page.wait_for_function(PLANNER_OPEN)
        page.click("#district-toggle-button", force=True)
        page.click("#district-toggle-button", force=True)
        page.wait_for_function(PLANNER_OPEN)
        assert seen.count("drift_district.py") == 1
        assert page.evaluate("window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries}).funds") == before
        assert page.page_errors == []
        browser.close()


def test_boot_fetches_neither_pack_and_narrowing_the_window_brings_the_phone_view(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 1280, "height": 800}, service_workers="block")
        context.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = context.new_page()
        seen = _record_requests(page)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "index.html#play")
        page.wait_for_function("!!window.pyodide && !!window.pyodide.globals.get('get_state')", timeout=90000)
        for name in ("drift_district.py", "lazy-packs.js", "modules.json", "phone.js"):
            assert name not in seen, name
        page.set_viewport_size({"width": 360, "height": 740})
        page.wait_for_function("document.documentElement.classList.contains('drift-phone')", timeout=30000)
        page.set_viewport_size({"width": 1280, "height": 800})
        page.wait_for_function("!document.documentElement.classList.contains('drift-phone')")
        page.set_viewport_size({"width": 360, "height": 740})
        page.wait_for_function("document.documentElement.classList.contains('drift-phone')")
        assert seen.count("phone.js") == 1
        assert errors == []
        browser.close()
