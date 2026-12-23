"""Example browser test: copy this file for a new browser test of Zero-G Shift's page.

It opens the real page (the shared helper starts a server and waits for the Python engine), plays the stored four-move answer of the first bay with
the arrow keys and checks that the bay is clear on screen and the page threw no script errors."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

KEYS = {"U": "ArrowUp", "D": "ArrowDown", "L": "ArrowLeft", "R": "ArrowRight"}


def test_playing_the_first_bay_with_the_arrow_keys_docks_the_crate_and_clears_it(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        assert page.text_content("#bay-heading") == "First Pallet"
        assert page.inner_text("#bay-status").startswith("0 of 1 crate docked")
        for d in "DRDL":                                         # the stored shortest line of bay first-pallet
            page.keyboard.press(KEYS[d])
        page.wait_for_selector("#verdict-card", state="visible")
        assert page.inner_text("#bay-status").startswith("1 of 1 crate docked")
        assert page.is_enabled("#next-button") and page.is_enabled("#back-button")
        assert page.page_errors == []
        browser.close()
