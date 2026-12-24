"""R4-HRMO-4: the phone's vertical scroll of decks with a small picture of every room."""
import json

import boards
import game
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


def test_thumbs_gives_one_picture_per_room_and_does_not_disturb_the_view():
    game.game.__init__()
    game.game.svg_due = True
    answer = call(action="thumbs")
    assert set(answer) == {"ok", "thumbs"} and set(answer["thumbs"]) == set(boards.ORDER)
    assert all(svg.startswith('<svg class="hr-thumb"') and "<text" not in svg for svg in answer["thumbs"].values())
    assert "svg" in call(action="open")["board"]
    game.game.svg_due = True
    call(action="thumbs")
    assert game.game.svg_due is True


def test_thumbs_shows_the_lines_you_have_laid():
    game.game.__init__()
    first = boards.BY_ID[boards.ORDER[0]]
    assert "hr-line" not in call(action="thumbs")["thumbs"][first.id]
    game.game.draw.load_answer(first.solution)
    assert "hr-line" in call(action="thumbs")["thumbs"][first.id]


def test_on_a_phone_the_decks_scroll_with_pictures_you_tap(base):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        page.click("#rooms-toggle-button")
        page.wait_for_selector("#rooms-body .room-thumb svg", state="visible")
        assert page.locator("#rooms-body .room-thumb svg").count() == 44
        assert page.is_hidden("#map-holder") and page.locator(".deck-jump button").count() == 5
        page.click("#map-show-button")
        assert page.is_visible("#map-holder")
        page.click(".deck-jump button >> nth=2")
        assert page.evaluate("document.activeElement.id").startswith("deck-")
        third = page.locator("#rooms-body section >> nth=2")
        name = third.locator(".rname >> nth=0").inner_text().split(". ", 1)[1]
        third.locator(".room-thumb >> nth=0").click()
        page.wait_for_selector("#rooms-panel", state="hidden")
        assert page.text_content("#board-heading") == name
        assert page.evaluate("document.documentElement.scrollWidth") <= 320 and page.page_errors == []
        browser.close()
        browser, page = open_game(p, base)
        page.click("#rooms-toggle-button")
        assert page.locator(".room-thumb").count() == 0 and page.is_visible("#map-holder") and page.is_hidden("#map-show-button")
        browser.close()
