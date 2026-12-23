"""Example browser test: copy this file for a new browser test of Radio Decode's page.

It opens the real page (the shared helper starts a server and waits for the Python engine), turns to the first station, chooses the decoder, reads the
symbols by typing letters and files the message, and checks that the Logbook count moved and the page threw no script errors."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

MESSAGE = "IS ANYONE ON THIS BAND?"


def read_first_message(page):
    page.click("#next-button")
    page.select_option("#decoder-1", "bits")
    letters = [c for c in MESSAGE if c.isalpha()]
    spots = page.query_selector_all("#tiles button.tile")
    assert len(spots) == len(letters)
    page.uncheck("#match-checkbox")
    page.click("#tiles button.tile >> nth=0")
    for letter in letters:
        page.keyboard.press(letter)


def test_the_first_message_can_be_tuned_read_and_filed(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        read_first_message(page)
        assert page.inner_text("#output") == MESSAGE
        page.click("#file-button")
        page.wait_for_selector("#verdict-card", state="visible")
        assert "Is anyone on this band?" in page.inner_text("#verdict-card")
        assert page.inner_text("#stat-decoded").startswith("1/")
        assert page.page_errors == []
        browser.close()
