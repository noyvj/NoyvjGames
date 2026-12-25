"""A working example of a browser test: deliver the first Evening with the mouse and a key, save locally, reload and find it again.
Copy this file for a new one (see browser_helpers.py)."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_deliver_the_first_evening_reload_and_it_is_still_kept(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.get_by_test_id("qp-say-s-A-hm-sd").click()
            page.get_by_test_id("qp-send").click()
            page.get_by_test_id("qp-say-s-A-sd-yw").click()
            page.keyboard.press("s")
            assert page.locator("#result-card").is_visible()
            assert page.locator("#stat-kept").inner_text() == "1/30"
            page.reload()
            page.wait_for_function("document.querySelector('#stat-kept').textContent === '1/30'", timeout=90000)
            assert page.page_errors == []
        finally:
            browser.close()
