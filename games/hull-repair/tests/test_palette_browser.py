"""R4-HRPC-8: Ctrl+K, type part of a room's name, Enter: its board opens. Escape closes the box and nothing else."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_ctrl_k_finds_a_room_and_opens_it(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.goto(base + "pc.html#play")
        page.wait_for_function("document.getElementById('engine-status').textContent === ''", timeout=90000)
        page.wait_for_selector("#find-room-button")
        page.keyboard.press("Control+k")
        page.wait_for_selector("#pc-palette-input", state="visible")
        assert page.locator("#pc-palette-list li").count() == 44
        page.keyboard.type("scrub")
        assert page.locator("#pc-palette-list li").count() >= 1
        wanted = page.inner_text('#pc-palette-list li[aria-selected="true"]').split(" · ")[0]
        page.keyboard.press("Enter")
        page.wait_for_selector("#pc-palette", state="hidden")
        assert page.text_content("#board-heading") == wanted and "crub" in wanted
        page.click("#find-room-button")
        page.keyboard.type("zzzz")
        assert page.locator("#pc-palette-list li").count() == 0
        page.keyboard.press("Escape")
        page.wait_for_selector("#pc-palette", state="hidden")
        assert not page.is_visible("#pc-menu-panel")
        assert page.text_content("#board-heading") == wanted and page.page_errors == []
        browser.close()
