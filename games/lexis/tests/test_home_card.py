"""R4-LEMO-7: the progress card on the phone home (opening) screen."""
import json

import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

from game import handle


def _home():
    return json.loads(handle(json.dumps({"action": "open"})))["home"]


def test_a_fresh_game_shows_nothing_decoded_and_the_first_goal():
    handle(json.dumps({"action": "reset"}))
    home = _home()
    assert (home["contacted"], home["planets"], home["signs"]) == (0, 3, 0)
    assert home["signs_total"] > 0 and home["goal"].startswith("Planet 1. ")


def test_a_right_guess_alone_does_not_move_the_card():
    handle(json.dumps({"action": "reset"}))
    before = _home()
    handle(json.dumps({"action": "write", "form": "0001", "gloss": "lamp"}))
    assert _home() == before


pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

CARD = "#opening-screen .lexis-home-card"


def test_the_card_is_on_the_phone_home_screen_only(base):
    with sync_playwright() as p:
        for width, shown in ((320, True), (1280, False)):
            browser, page = open_game(p, base, width, 720)
            page.goto(base + "index.html")
            page.reload()
            page.wait_for_selector(CARD, state="attached", timeout=90000)
            assert page.locator(CARD).is_visible() is shown
            if shown:
                text = page.inner_text(CARD)
                assert "Planets contacted" in text and "0 of 3" in text and "Next goal" in text
                assert page.evaluate("document.documentElement.scrollWidth") <= width
            assert page.page_errors == []
            browser.close()
