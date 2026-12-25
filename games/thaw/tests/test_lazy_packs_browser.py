"""LZ-4 in a real browser: nothing of More to do is fetched at boot, it opens on demand, a failed download leaves the
game and its save alone and can be tried again, and pressing twice is harmless."""
import json

import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

PACK_FILES = ("thaw_more.py", "thaw_fieldrules.py", "more.js", "more-panel.js", "more-panel.css", "ice_cores.json")
SAVE = "(() => JSON.stringify(window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries})))()"


def _watch(page):
    seen = []
    page.context.on("request", lambda r: seen.append(r.url.split("?")[0].rsplit("/", 1)[-1]))
    return seen


def test_more_to_do_loads_only_when_opened_and_only_once(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        page.wait_for_function("!!document.querySelector('#more-stub button')")
        fetched = page.evaluate("performance.getEntriesByType('resource').map((e) => e.name.split('/').pop())")
        assert not [name for name in PACK_FILES if name in fetched]
        before = page.evaluate(SAVE)
        seen = _watch(page)
        page.evaluate("(() => { const b = document.querySelector('#more-stub button'); b.click(); b.click(); })()")
        page.wait_for_selector(".more-dialog", state="visible")
        assert page.locator(".more-overlay").count() == 1 and page.locator(".more-strip").count() == 1
        assert sorted(n for n in seen if n in PACK_FILES) == sorted(PACK_FILES)
        page.get_by_role("tab", name="Ice cores").click()
        assert "Cores found: 0 of 30" in page.inner_text(".more-body")
        page.keyboard.press("Escape")
        assert page.evaluate("document.activeElement.className").endswith("more-open")
        page.click(".more-strip .more-open")
        page.wait_for_selector(".more-dialog", state="visible")
        assert len([n for n in seen if n == "thaw_more.py"]) == 1
        assert page.evaluate(SAVE) == before and page.page_errors == []
        browser.close()


def test_a_pack_that_cannot_be_fetched_leaves_the_game_alone_and_can_be_retried(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.wait_for_function("!!document.querySelector('#more-stub button')")
        page.context.route("**/thaw_more.py", lambda route: route.abort())
        before = page.evaluate(SAVE)
        page.click("#more-stub button")
        page.wait_for_selector(".noyvj-pack-close")
        page.click(".noyvj-pack-close")
        page.wait_for_function("!document.querySelector('#more-stub button').hasAttribute('aria-busy')")
        assert page.locator(".more-overlay").count() == 0
        assert page.evaluate(SAVE) == before
        page.click("#advance-round-button")
        page.wait_for_function("document.querySelector('#round-display').innerText === 'Round 2'")
        page.context.unroute("**/thaw_more.py")
        page.click("#more-stub button")
        page.wait_for_selector(".more-dialog", state="visible")
        assert json.loads(page.evaluate("window.pyodide.globals.get('more_state')()"))["fleet"]["max"] == 6
        assert page.page_errors == []
        browser.close()


def test_without_the_ice_core_list_the_rest_still_opens(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 800)
        page.wait_for_function("!!document.querySelector('#more-stub button')")
        page.context.route("**/ice_cores.json", lambda route: route.abort())
        page.click("#more-stub button")
        page.wait_for_selector(".noyvj-pack-close")
        page.click(".noyvj-pack-close")
        page.wait_for_selector(".more-dialog", state="visible")
        page.get_by_role("tab", name="Ice cores").click()
        assert "could not be loaded" in page.inner_text(".more-body")
        assert page.page_errors == []
        browser.close()
