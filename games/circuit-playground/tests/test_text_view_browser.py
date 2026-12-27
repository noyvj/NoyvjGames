"""R4-XG-18: the board in words (Tools, Text view of the drawings), from the real engine: it follows the state and saves nothing."""

import pytest
from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


def words(page):
    return page.evaluate("window.NoyvjTextView.describe()")


def saved(page):
    return page.evaluate("JSON.stringify(window.NoyvjRuns.state())")


@pytest.mark.parametrize("width", [360, 1280])
def test_the_board_is_said_in_words_and_follows_the_state(base, width):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, 800)
        page.wait_for_function("window.NoyvjTextAdapters && window.NoyvjRuns && window.NoyvjTextView")
        first = words(page)[0]
        assert first["title"] == "The board in words" and "0 of 24 spaces in use" in first["lines"][0], first
        for request in ('{"action": "place", "kind": "battery"}', '{"action": "place", "kind": "lamp"}', '{"action": "wire", "a": "0a", "b": "1a"}'):
            page.evaluate("(r) => window.pyodide.globals.get('handle')(r)", request)
        before = saved(page)
        rows = words(page)[0]["rows"]
        assert rows[0][0] == "Battery 1" and "to Lamp 1" in rows[0][3] and saved(page) == before, rows
        assert not [w for w in str(words(page)).split("'") if "undefined" in w or "NaN" in w or "[object" in w]
        page.evaluate("window.NoyvjTextView.open()")
        assert "The board in words" in page.text_content("dialog.noyvj-dialog")
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        assert not page.page_errors
        browser.close()
