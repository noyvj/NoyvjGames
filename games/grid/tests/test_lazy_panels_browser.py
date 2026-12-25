"""LZ-4: the optional panels (modules.json) are fetched when first opened, a missing pack fails gracefully, opening
twice fetches once, and a save that used those panels loads unchanged without any of them."""
import json

import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

LAZY_FILES = ("grid_curve.py", "grid_haunt.py", "grid_tiles.py", "grid_tiles_ui.py", "grid_script.py",
              "grid_script_ui.py", "grid_coop.py", "grid_coop_ui.py", "grid_terminal.py")
ROUND_TRIP = """(book) => {
  const get = () => window.pyodide.globals.get("get_state")().toJs({dict_converter: Object.fromEntries});
  const save = get();
  save.career.book = Object.assign({}, save.career.book, book);
  window.pyodide.globals.get("load_state")(window.pyodide.toPy(save));
  return get().career.book;
}"""


def _open(page, panel_id):
    page.evaluate("(id) => { const d = document.getElementById(id); d.open = false; d.open = true; }", panel_id)


def _body(page, panel_id):
    return page.evaluate("(id) => document.getElementById(id + '-body').textContent", panel_id)


def _wait_body(page, panel_id, text):
    page.wait_for_function("([id, t]) => document.getElementById(id + '-body').textContent.includes(t)",
                           arg=[panel_id, text], timeout=20000)


def test_panels_load_on_first_open_and_fail_gracefully(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        fetched = []
        page.on("request", lambda request: fetched.append(request.url.rsplit("/", 1)[-1]))
        missing = {"on": True}
        page.route("**/grid_haunt.py", lambda route: route.fulfill(status=404, body="no") if missing["on"] else route.continue_())
        page.reload()
        page.wait_for_function("document.querySelector('#coal-build-button').textContent !== 'Loading...'", timeout=90000)
        assert [name for name in fetched if name in LAZY_FILES] == []

        # A save that used these panels keeps its records without any of their code.
        used = {"haunt:0": 1, "coop:1": 1, "tiles:4": 1, "script:1": 2}
        book = page.evaluate(ROUND_TRIP, used)
        assert {key: book.get(key) for key in used} == used
        assert [name for name in fetched if name in LAZY_FILES] == []

        before = page.evaluate("() => JSON.stringify(window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries}))")
        _open(page, "haunt-panel")
        page.click("button:has-text('Not now')")
        _wait_body(page, "haunt-panel", "Your game is unchanged")
        after = page.evaluate("() => JSON.stringify(window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries}))")
        assert json.loads(after) == json.loads(before)
        page.click("#advance-round-button")  # the rest of the game carries on
        page.wait_for_function("document.querySelector('#round-display').innerText === 'Round 2'")

        missing["on"] = False
        _open(page, "haunt-panel")
        _wait_body(page, "haunt-panel", "Solved ")
        assert "Solved 1 of" in _body(page, "haunt-panel")

        for panel_id, text in (("terminal-panel", "GRID CONTROL"), ("tiles-panel", "words"), ("coop-panel", "players")):
            _open(page, panel_id)
            _wait_body(page, panel_id, text)
            _open(page, panel_id)
        assert fetched.count("grid_terminal.py") == 1 and fetched.count("grid_coop_ui.py") == 1
        assert page.page_errors == []
        browser.close()
