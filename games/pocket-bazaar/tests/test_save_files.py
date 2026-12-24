"""R4-PBPC-10: the Desktop page's file-style list of saved stalls."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from test_stall_scene import _desktop  # noqa: E402

VIEW = "k => window.PocketBazaarApp.view[k]"


def test_save_load_and_delete_a_stall_file_with_keys_and_buttons(base):
    with sync_playwright() as p:
        browser, page = _desktop(p, base)
        page.locator("#pc-menu-button").click()
        page.locator("#slots-toggle-button").click()
        rows = page.locator(".slot-row")
        assert rows.count() == 6
        assert "empty" in rows.nth(0).inner_text()
        page.wait_for_function("document.activeElement.classList.contains('slot-row')")
        page.keyboard.press("Enter")                                  # an empty file: Enter saves into it
        text = rows.nth(0).inner_text()
        assert "stall-1.sav" in text and "500 coins" in text and "Day 1" in text
        assert rows.nth(0).locator(".thumb-item").count() == 2
        page.evaluate("() => { const A = window.PocketBazaarApp; A.engine.loadState(window.pyodide.toPy({coins: 7})); }")
        assert page.evaluate(VIEW, "coins") == 7
        page.locator(".slot-commands [data-command=load]").click()
        page.get_by_role("button", name="Load", exact=True).last.click()
        page.wait_for_function("window.PocketBazaarApp.view.coins === 500")
        rows.nth(0).focus()
        page.keyboard.press("ArrowDown")
        assert rows.nth(1).get_attribute("aria-selected") == "true"
        page.keyboard.press("ArrowUp")
        page.keyboard.press("Delete")
        page.get_by_role("button", name="Delete", exact=True).last.click()
        assert "empty" in rows.nth(0).inner_text()
        assert page.page_errors == []
        browser.close()


def test_the_classic_page_keeps_the_files_button_hidden(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        assert page.locator("#slots-toggle-button").is_hidden()
        browser.close()
