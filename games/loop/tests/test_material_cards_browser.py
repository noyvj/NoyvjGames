"""GH-22: the real page's Material cards panel names its source and date (live read or dated snapshot)."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_cards_panel_names_its_source_and_date(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click("#cards-panel summary")
        page.wait_for_function("document.getElementById('cards-summary').innerText.includes('Material cards (0 of 24)')")
        assert page.locator("#cards-list li").count() == 24
        for _ in range(30):
            text = page.inner_text("#cards-source")
            if "read live on" in text or "dated snapshot" in text:
                break
            page.wait_for_timeout(500)
        assert "Wikipedia" in text and ("read live on" in text or "dated snapshot" in text)
        assert page.page_errors == []
        browser.close()
