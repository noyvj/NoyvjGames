"""LZ-4 in a real browser: the Activities pack is not part of the first screen, arrives by itself, and a failed download
leaves the game alone and can be tried again."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

PACK_URL = "**/games/canopy/canopy_runs.py*"


def test_the_pack_arrives_after_the_game_and_the_panel_opens(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_function("window.CanopyGrove !== undefined")
        assert page.evaluate("pyodide.globals.get('activities_ready')()") is True
        page.click("#grove-toggle-button")
        page.wait_for_selector("#grove-panel:not([hidden]) .grove-card")
        assert not page.page_errors
        browser.close()


def test_a_failed_download_leaves_the_game_alone_and_the_button_tries_again(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        ctx.route(PACK_URL, lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "index.html#play")
        page.wait_for_function("!!window.pyodide && !!window.pyodide.globals.get('get_state')", timeout=90000)
        page.wait_for_function("document.querySelector('#clear-button').textContent !== 'Loading...'")
        page.click("#plot-0")
        page.click("#clear-button")
        assert page.evaluate("window.CanopyGrove === undefined")
        assert page.evaluate("pyodide.runPython('get_state()[\"plots\"][0][\"state\"]')") == "bare"
        page.click("#grove-toggle-button")
        page.wait_for_selector("#noyvj-pack-card button")
        ctx.unroute(PACK_URL)
        page.get_by_role("button", name="Try again").click()
        page.wait_for_selector("#grove-panel:not([hidden]) .grove-card")
        assert not errors
        browser.close()
