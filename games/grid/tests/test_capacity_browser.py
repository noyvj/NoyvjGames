"""R4-GR-10 in the real page: each plant's nameplate beside what it really delivers, with the source named."""
import pytest
from browser_helpers import open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_capacity_table_shows_real_output_and_its_source(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_function("document.querySelector('#coal-build-button').textContent !== 'Loading...'")
        page.click("#capacity-factor-panel summary")
        page.wait_for_function("document.querySelectorAll('#capacity-factor-table .shadow-row').length === 7")
        source = page.inner_text("#capacity-factor-source")
        assert "Electric Power Monthly" in source and "dated snapshot" in source
        table = page.inner_text("#capacity-factor-table")
        assert "Solar" in table and "Nuclear" in table
        assert page.page_errors == []
        browser.close()
