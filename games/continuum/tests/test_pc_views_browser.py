"""The Desktop page's pointer features in a real browser (R4-COPC-2 to 10). Skips without playwright."""

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from pointer_helpers import fits, open_page  # noqa: E402


def test_hovering_or_focusing_a_building_shows_its_card_and_escape_hides_it(base):
    with sync_playwright() as p:
        browser, page = open_page(p, base)
        page.hover("#hamlet-shelter-main")
        page.wait_for_selector("#cx-building-card:visible")
        text = page.inner_text("#cx-building-card")
        assert "Shelter" in text and "shelter places" in text and "Build one more" in text
        assert page.get_attribute("#hamlet-shelter-main", "aria-describedby") == "cx-building-card"
        page.keyboard.press("Escape")
        assert page.locator("#cx-building-card").is_hidden()
        assert page.locator("#pc-menu-panel").is_hidden()
        page.mouse.move(2, 2)
        page.focus("#hamlet-foragers-main")
        page.wait_for_selector("#cx-building-card:visible")
        assert "foragers working" in page.inner_text("#cx-building-card")
        assert page.errors == []
        browser.close()
