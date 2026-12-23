"""Browser test for the round scrubber (C-15): play two rounds, open "Look back at past rounds" and slide to round 1."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_look_back_slider_shows_round_one_after_two_rounds(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_function("document.querySelector('#coal-build-button').textContent !== 'Loading...'")
        page.click("#solar-build-button")
        page.click("#advance-round-button")
        page.wait_for_function("document.querySelector('#round-display').innerText === 'Round 2'")
        page.click("#advance-round-button")
        page.wait_for_function("document.querySelector('#round-display').innerText === 'Round 3'")
        page.click("#scrub-panel summary")  # text inside a closed details cannot be read
        page.eval_on_selector("#scrub-slider", "el => { el.value = '1'; el.dispatchEvent(new Event('input', {bubbles: true})); }")
        page.wait_for_function("document.querySelector('#scrub-readout').innerText.startsWith('Round 1:')")
        assert "Solar 1" in page.inner_text("#scrub-readout")
        assert page.page_errors == []
        browser.close()
