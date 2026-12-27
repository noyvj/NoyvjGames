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
        assert all(part["title"] != "The station network in words" for part in words(page))     # no round on the desk
        page.click("#idle-start-button")
        before = saved(page)
        first = words(page)[0]
        assert first["title"] == "The station network in words" and "fuel" in first["rows"][0][2], first
        assert saved(page) == before
        station = page.evaluate("""() => JSON.parse(window.pyodide.globals.get('handle')('{"action": "open"}')).desk.next[0]""")
        page.evaluate("""(station) => window.pyodide.globals.get('handle')(JSON.stringify({action: 'go', station}))""", station["id"])
        assert station["name"] in words(page)[0]["lines"][0]
        assert not [w for w in str(words(page)).split("'") if "undefined" in w or "NaN" in w or "[object" in w]
        page.evaluate("window.NoyvjTextView.open()")
        assert "The station network in words" in page.text_content("dialog.noyvj-dialog")
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        assert not page.page_errors
        browser.close()
