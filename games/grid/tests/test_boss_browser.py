"""Browser test for the opt-in boss rounds (GC-10): the button shows the preview, the round before warns of the boss."""
import pytest
from browser_helpers import open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_boss_rounds_toggle_shows_the_next_boss_round(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_function("document.querySelector('#coal-build-button').textContent !== 'Loading...'")
        assert page.is_hidden("#boss-display")
        page.click("#boss-toggle-button")
        page.wait_for_function("document.querySelector('#boss-toggle-button').innerText === 'Boss rounds: ON'")
        assert page.inner_text("#boss-display") == "Next boss round: round 8 (Heatwave)."
        for n in range(2, 8):
            page.click("#advance-round-button")
            page.wait_for_function(f"document.querySelector('#round-display').innerText === 'Round {n}'")
        assert page.inner_text("#boss-display").startswith("Next round is a boss round: Heatwave.")
        assert page.page_errors == []
        browser.close()
