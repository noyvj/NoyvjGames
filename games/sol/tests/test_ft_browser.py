"""The round-4 features in a real page: buttons, dialog and hooks that need the browser."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

READY = "window.SolFt && document.querySelector('#more-toggle-button') && !document.querySelector('#click-button').disabled"


def _open(p, base, width=360, height=740):
    browser, page = open_game(p, base, width, height)
    page.wait_for_function(READY)
    page.wait_for_selector(".ft-step")
    return browser, page


def _tile(page, feature):
    page.evaluate("id => window.SolFt.show(id)", feature)
    return page.locator("#sol-more")


def _state(page, script):
    """Changes the saved game through get_state / load_state: `script` edits the dict `d`."""
    page.evaluate("""script => { const get = window.pyodide.globals.get("get_state"), load = window.pyodide.globals.get("load_state");
      const d = JSON.parse(window.pyodide.globals.get("get_save_state_json")()); new Function("d", script)(d);
      load(window.pyodide.toPy(d)); }""", script)


def test_why_status_and_buy_amounts(base):
    with sync_playwright() as p:
        browser, page = _open(p, base)
        _tile(page, "why")
        assert "mines by itself" in page.inner_text("#sol-more-body")
        page.keyboard.press("Escape")
        page.keyboard.press("Escape")
        assert page.locator("#sol-more").is_hidden()
        page.click("#earth-view .ft-step button[data-step='10']")
        assert "10 Auto-Miners" in page.inner_text("#buy-generator-button")
        page.click("#earth-view .ft-step button[data-step='1']")
        _state(page, "d.planet_state.Earth.generator_count = 5; d.planet_state.Earth.ecology_health = 30;")
        page.wait_for_selector("#earth-view .ft-warn:not([hidden])")
        assert page.page_errors == []
        browser.close()


def test_auto_pause_on_low_ecology(base):
    with sync_playwright() as p:
        browser, page = _open(p, base, 1280, 800)
        page.evaluate("localStorage.setItem('sol-auto-pause', 'true')")
        page.wait_for_timeout(1300)
        _state(page, "d.planet_state.Earth.generator_count = 9; d.planet_state.Earth.ecology_health = 30;")
        page.wait_for_timeout(1300)
        page.wait_for_function("window.NoyvjTime.get('sol').paused", timeout=15000)
        assert page.page_errors == []
        browser.close()
