"""I-11 in the real page: the wording choice rewrites the visible words (and the words the game writes after a round),
and Numbers only hides the dot stream. Both survive a reload."""
import pytest
from browser_helpers import open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_wording_and_numbers_only_change_the_page_and_persist(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        assert page.inner_text("#arrivals-display").startswith("Arrivals this round")
        page.click("#settings-toggle-button")
        page.click("#vocab-residents-button")
        assert page.inner_text("#arrivals-display").startswith("New residents this round")
        assert page.get_attribute("#vocab-residents-button", "aria-pressed") == "true"
        assert page.inner_text("#vocab-arrivals-button") == "Arrivals"  # the buttons keep their own names
        page.click("#housing-invest-button")
        page.click("#advance-round-button")
        page.wait_for_function("document.getElementById('round-display').innerText.includes('2')")
        assert page.inner_text("#total-arrivals-display").startswith("Total new residents")
        page.click("#vocab-newcomers-button")
        assert page.inner_text("#arrivals-display").startswith("Newcomers this round")
        assert page.is_visible(".arrival-stream")
        page.click("#numbers-only-toggle-button")
        assert page.evaluate("document.documentElement.classList.contains('numbers-only')")
        assert not page.is_visible(".arrival-stream")
        assert page.inner_text("#numbers-only-toggle-button") == "Numbers only: On"
        page.reload()
        page.wait_for_function("document.getElementById('arrivals-display').innerText.length > 0")
        page.wait_for_function("document.getElementById('arrivals-display').innerText.startsWith('Newcomers')")
        assert page.evaluate("document.documentElement.classList.contains('numbers-only')")
        page.click("#settings-toggle-button")
        page.click("#settings-reset-button")
        assert page.inner_text("#arrivals-display").startswith("Arrivals this round")
        assert page.is_visible(".arrival-stream")
        assert page.page_errors == []
        browser.close()
