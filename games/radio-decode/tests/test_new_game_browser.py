"""The opening screen and the Logbook kept in this browser: New Game asks before it empties anything, and keeps a copy when it does."""
import pytest
from browser_helpers import READY, open_game  # the `base` fixture comes from conftest.py
from test_example_browser import read_first_message

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


@pytest.mark.parametrize("answer, decoded", [("cancel", "1/50"), ("confirm", "0/50")])
def test_new_game_never_empties_the_local_logbook_without_asking(base, answer, decoded):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        read_first_message(page)
        page.click("#file-button")
        page.wait_for_selector("#verdict-card", state="visible")
        page.goto(base + "index.html")
        page.wait_for_selector("#opening-screen [data-action='new']")
        page.wait_for_function(READY, timeout=90000)
        page.click("#opening-screen [data-action='new']")
        page.wait_for_selector("[data-testid='confirm-dialog-%s']" % answer)
        assert "1 decoded message" in page.inner_text("[data-testid='confirm-dialog-message']")
        assert page.inner_text("#stat-decoded") == "1/50"
        page.click("[data-testid='confirm-dialog-%s']" % answer)
        assert page.inner_text("#stat-decoded") == decoded
        if answer == "confirm":
            assert '"n01"' in page.evaluate("localStorage.getItem('radio-decode:before-new')")
        assert page.page_errors == []
        browser.close()
