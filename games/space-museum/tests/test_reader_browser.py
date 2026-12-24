"""Another game's local save becomes an object in the real page, and that save is left exactly as it was."""

import json

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_an_achievement_from_another_game_arrives_and_its_save_is_untouched(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            other = json.dumps({"achievements_earned": ["underway"], "keep": "as is"})
            page.evaluate("value => { localStorage.setItem('tide:state', value); localStorage.setItem('sol:state', 'not json'); }", other)
            page.reload()
            page.wait_for_function("document.documentElement.getAttribute('data-museum-read') === 'done'", timeout=90000)
            page.wait_for_selector('#tray-list [data-object="s.tide.underway"]')
            assert "Glass Float" in page.locator('#tray-list [data-object="s.tide.underway"]').inner_text()
            assert "New arrival" in page.locator('#tray-list [data-object="s.tide.underway"]').inner_text()
            assert page.evaluate("localStorage.getItem('tide:state')") == other
            assert page.evaluate("localStorage.getItem('sol:state')") == "not json"
            assert "bonus): 1." in page.locator("#donations-line").inner_text()
            page.locator('#tray-list [data-object="s.tide.underway"]').click()
            assert "From Tide" in page.locator("#card-source").inner_text()
            page.get_by_test_id("space-museum-place").click()
            assert "Glass Float" in page.locator("#slot-list").inner_text()
            assert page.page_errors == []
        finally:
            browser.close()
