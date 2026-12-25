"""The Activities panel opens on the real page, on a phone-width screen and a wide one."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


@pytest.mark.parametrize("width", [320, 1280])
def test_every_activity_opens_without_errors_or_sideways_scroll(base, width):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width, 800)
        page.wait_for_function("window.CanopyGrove !== undefined")
        page.click("#grove-toggle-button")
        page.wait_for_selector("#grove-panel:not([hidden]) .grove-card")
        ids = page.eval_on_selector_all(".grove-card", "nodes => nodes.map(n => n.id)")
        assert ids
        for card in ids:
            page.click("#" + card)
            page.wait_for_selector("#grove-back")
            assert page.evaluate("document.documentElement.scrollWidth") <= width + 1, card
            page.click("#grove-back")
        assert page.page_errors == []
        browser.close()
