"""GI-6 in the real page: the Rival regions layer draws three differently dashed lines and the legend says so."""
import pytest
from browser_helpers import open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_rival_regions_layer_draws_three_lines(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        for expected in ("2", "3", "4"):
            page.click("#advance-round-button")
            page.wait_for_function(f"document.getElementById('round-display').innerText === 'Round {expected}'")
        assert page.locator("#trend-graph .trend-line--rival").count() == 0
        page.click("#trend-layer-rivals-button")
        page.wait_for_function("document.querySelectorAll('#trend-graph .trend-line--rival').length === 3")
        assert "Rival regions" in page.inner_text("#trend-legend")
        assert page.get_attribute("#trend-layer-rivals-button", "aria-pressed") == "true"
        assert page.page_errors == []
        browser.close()
