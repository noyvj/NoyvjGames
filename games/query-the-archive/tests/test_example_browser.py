"""The playable slice in a real browser: the Python engine (and Pyodide's sqlite3 package) loads, a slip is filed by typing its query, the locks hold,
and the saved records come back without running anything. Copy this file for a new browser test."""

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


def test_file_the_first_slip_and_be_turned_down_for_a_write(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.fill("#editor", "SELECT name FROM crew")
        page.click("#search-button")
        assert "Stamped and filed" in page.text_content("#verdict-title")
        assert page.locator("#result-wrap tbody tr").count() == 40
        assert page.text_content("#stat-filed") == "1/%d" % page.locator(".drawer").count()
        page.fill("#editor", "DELETE FROM crew")
        page.press("#editor", "Control+Enter")
        assert "does not forget" in page.text_content("#verdict-title")
        page.fill("#editor", "SELECT COUNT(*) FROM crew")
        page.click("#search-button")
        assert "40" in page.text_content("#result-wrap")
        page.reload()
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        assert page.input_value("#editor") == "SELECT COUNT(*) FROM crew"
        assert page.is_hidden("#result-box")                     # nothing is run on load
        assert not page.page_errors, page.page_errors
        browser.close()
