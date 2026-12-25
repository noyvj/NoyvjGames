"""LZ-4 in a real browser: nothing of More to do is fetched at boot, it arrives once play starts, a failed download
leaves the game and its save alone and can be tried again, and pressing twice is harmless."""
import json

import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

PACK_FILES = ("loop_crewrules.py", "loop_city.py", "loop_more.py", "more.js", "more-panel.js", "more-panel.css")
SAVE = "(() => JSON.stringify(window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries})))()"
FETCHED = "performance.getEntriesByType('resource').map((e) => e.name.split('/').pop())"


def _watch(page):
    seen = []
    page.context.on("request", lambda r: seen.append(r.url.split("?")[0].rsplit("/", 1)[-1]))
    return seen


def test_a_visit_without_play_fetches_no_pack_and_pressing_twice_loads_each_once(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        page.wait_for_selector("#more-stub button")
        fetched = page.evaluate(FETCHED)
        assert not [name for name in PACK_FILES + ("lazy-packs.js", "modules.json") if name in fetched]
        before = page.evaluate(SAVE)
        seen = _watch(page)
        page.evaluate("(() => { const b = document.querySelector('#more-stub button'); b.click(); b.click(); })()")
        page.wait_for_selector(".more-dialog", state="visible")
        assert page.locator(".more-overlay").count() == 1 and page.locator(".more-strip").count() == 1
        assert sorted(n for n in seen if n in PACK_FILES) == sorted(PACK_FILES)
        page.keyboard.press("Escape")
        assert page.evaluate("document.activeElement.className").endswith("more-open")
        page.click(".more-strip .more-open")
        page.wait_for_selector(".more-dialog", state="visible")
        assert len([n for n in seen if n == "loop_more.py"]) == 1
        assert page.evaluate(SAVE) == before and page.page_errors == []
        browser.close()


def test_playing_loads_the_extras_quietly_and_a_returning_device_gets_them_at_start(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.wait_for_selector("#more-stub button")
        page.evaluate("document.getElementById('repair-invest-button').click()")
        page.wait_for_selector(".more-strip .more-open", state="attached")
        page.wait_for_function("(localStorage.getItem('loop-more-v1') || '').includes('tink')")
        assert page.locator(".more-overlay").count() == 1 and page.locator(".more-overlay").is_hidden()
        page.reload()
        page.wait_for_selector(".more-strip .more-open", state="attached", timeout=90000)
        assert page.locator("#more-stub").count() == 0 and page.page_errors == []
        browser.close()


def test_a_pack_that_cannot_be_fetched_leaves_the_game_alone_and_can_be_retried(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.wait_for_selector("#more-stub button")
        page.context.route("**/loop_more.py", lambda route: route.abort())
        before = page.evaluate(SAVE)
        page.evaluate("document.querySelector('#more-stub button').click()")
        page.wait_for_selector(".noyvj-pack-close")
        page.click(".noyvj-pack-close")
        page.wait_for_function("!document.querySelector('#more-stub button').hasAttribute('aria-busy')")
        assert page.locator(".more-overlay").count() == 0
        assert page.evaluate(SAVE) == before
        page.evaluate("document.getElementById('advance-cycle-button').click()")
        page.wait_for_function("document.querySelector('#cycle-display').innerText === 'Cycle 2'")
        page.context.unroute("**/loop_more.py")
        page.evaluate("document.querySelector('#more-stub button').click()")
        page.wait_for_selector(".more-dialog", state="visible")
        state = json.loads(page.evaluate("window.pyodide.globals.get('more_state')()"))
        assert state["crew"]["max"] == 5
        assert page.page_errors == []
        browser.close()


def test_without_the_loader_the_button_says_so_and_works_later(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 800)
        page.wait_for_selector("#more-stub button")
        page.context.route("**/shared/lazy-packs.js", lambda route: route.abort())
        page.click("#more-stub button")
        page.wait_for_function("document.querySelector('#more-stub p').textContent.includes('could not be loaded')")
        page.context.unroute("**/shared/lazy-packs.js")
        page.click("#more-stub button")
        page.wait_for_selector(".more-dialog", state="visible")
        assert page.page_errors == []
        browser.close()


def test_a_scrap_station_save_shows_its_look_once_loaded(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 800)
        page.wait_for_selector("#more-stub button")
        page.evaluate("""(() => {
            const state = window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries});
            state.scrap_station = true;
            window.pyodide.globals.get('load_state')(window.pyodide.toPy(state));
        })()""")
        page.wait_for_function("document.documentElement.getAttribute('data-loop-station') === 'true'")
        assert json.loads(page.evaluate(SAVE))["scrap_station"] is True
        assert page.page_errors == []
        browser.close()


def test_hotkeys_do_nothing_behind_an_open_dialog(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 800)
        page.wait_for_selector("#more-stub button")
        funds = "document.getElementById('funds-display').textContent"
        page.click("#levels-open-button")
        page.get_by_text("Arrow keys move between levels").click()
        page.keyboard.press("1")
        assert page.evaluate(funds) == "Funds: 300"
        page.keyboard.press("Escape")
        page.click("#more-stub button")
        page.wait_for_selector(".more-dialog", state="visible")
        page.locator(".more-head h2").click()
        page.keyboard.press("1")
        page.evaluate("document.activeElement.blur()")
        page.keyboard.press("t")
        assert page.evaluate(funds) == "Funds: 300" and page.page_errors == []
        page.keyboard.press("Escape")
        page.wait_for_selector(".more-dialog", state="hidden")
        browser.close()
