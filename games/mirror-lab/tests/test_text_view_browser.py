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
        before = saved(page)
        first = words(page)[0]
        assert first["title"] == "The bench in words" and "crossed by the white beam" in str(first["rows"]), first
        assert saved(page) == before
        slot = page.evaluate("""() => { const r = JSON.parse(window.pyodide.globals.get('handle')('{"action": "open"}')).bench.rows;
            for (let y = 0; y < r.length; y++) { const x = r[y].indexOf('o'); if (x >= 0) return [y, x]; } }""")
        page.evaluate("""([r, c]) => window.pyodide.globals.get('handle')(JSON.stringify({action: 'place', r, c, piece: 'mirror'}))""", slot)
        assert "mirror" in words(page)[0]["rows"][slot[0]][slot[1]].lower()
        assert not [w for w in str(words(page)).split("'") if "undefined" in w or "NaN" in w or "[object" in w]
        page.evaluate("window.NoyvjTextView.open()")
        assert "The bench in words" in page.text_content("dialog.noyvj-dialog")
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        assert not page.page_errors
        browser.close()
