"""LZ-4: the arcade games are a lazy pack (modules.json). In a real page: nothing of them is fetched at boot, pressing a
game button fetches them once and opens that game, a failed fetch leaves the farm and save alone and can be retried,
and a save made with the games loaded reads back unchanged without them."""
import json

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import open_game  # noqa: E402

PACK_FILES = ("blitz", "racer", "boutique", "cafe", "sprint", "arcade", "games", "amis", "registry")


def _pack_requests(page):
    seen = []
    page.on("request", lambda r: seen.append(r.url.rsplit("/", 1)[1])
            if any(r.url.endswith(f"/champ_minigames_{k}.py") for k in PACK_FILES) else None)
    return seen


def test_games_load_on_the_first_press_once_and_open_the_game_pressed(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        fetched = _pack_requests(page)
        assert page.evaluate("window.pyodide.globals.get('blitz_tick') === undefined")
        page.evaluate("document.getElementById('blitz-toggle-button').click();"
                      "document.getElementById('blitz-toggle-button').click()")  # a double press opens, never re-closes
        page.wait_for_selector("#blitz-panel", state="visible", timeout=30000)
        assert page.locator("#minigames-loading").is_hidden()
        page.click("#blitz-start-button")
        page.wait_for_function("document.querySelectorAll('#blitz-choices button, #blitz-choices input').length > 0")
        start = page.inner_text("#blitz-time-display")
        page.wait_for_function(f"document.querySelector('#blitz-time-display').textContent !== {json.dumps(start)}")
        page.evaluate("document.getElementById('racer-toggle-button').click()")
        page.wait_for_selector("#racer-panel", state="visible")
        assert sorted(fetched) == sorted(f"champ_minigames_{k}.py" for k in PACK_FILES)
        assert page.errors == []
        browser.close()


def test_a_missing_pack_leaves_the_farm_working_and_a_second_press_retries(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        before = page.evaluate("JSON.stringify(window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries}))")
        page.context.route("**/champ_minigames_cafe.py", lambda route: route.fulfill(status=404, body="no"))
        page.click("#water-options-toggle-button")
        page.wait_for_selector("#water-options-panel", state="visible")
        page.wait_for_function("/could not be loaded/.test(document.getElementById('minigames-loading').textContent)")
        page.evaluate("document.getElementById('cafe-toggle-button').click()")
        page.wait_for_function("/could not be loaded/.test(document.getElementById('minigames-loading').textContent)")
        assert page.locator("#cafe-panel").is_hidden()
        after = page.evaluate("JSON.stringify(window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries}))")
        assert after == before
        page.context.unroute("**/champ_minigames_cafe.py")
        page.evaluate("document.getElementById('cafe-toggle-button').click()")
        page.wait_for_selector("#cafe-panel", state="visible", timeout=30000)
        assert page.locator("#minigames-loading").is_hidden()
        assert page.errors == []
        browser.close()


def test_water_options_lists_the_games_once_the_pack_is_in(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click("#water-options-toggle-button")
        page.wait_for_function("/Verb Racer/.test(document.getElementById('water-options-panel').textContent)", timeout=30000)
        assert page.errors == []
        browser.close()


def test_on_a_phone_the_first_opened_game_is_brought_into_view(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.click("[data-tab=games]")
        page.click(".champ-game-card[data-for=blitz-toggle-button]")
        page.wait_for_selector("#blitz-panel", state="visible", timeout=30000)
        page.wait_for_function("(() => { const r = document.getElementById('blitz-panel').getBoundingClientRect();"
                               " return r.top < innerHeight - 100 && r.bottom > 100; })()")
        assert page.errors == []
        browser.close()
