"""F-3 in the real page: the replay slider reads one round at a time and the markers name that round's purchases."""
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import open_game  # noqa: E402


def test_round_replay_slider_steps_through_rounds(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click("#grow-herd-button")
        page.click("#advance-round-button")
        page.evaluate("document.getElementById('collection-extras').open = true")
        assert page.get_attribute("#round-replay-slider", "max") == "1"
        assert "Round 2: herd 1" in page.inner_text("#round-replay-readout")
        page.evaluate("(() => { const el = document.getElementById('round-replay-slider'); el.value = '0';"
                      " el.dispatchEvent(new Event('input', {bubbles: true})); })()")
        assert "Round 1: herd 0" in page.inner_text("#round-replay-readout")
        assert "Nothing bought this round." in page.inner_text("#round-replay-markers")
        page.evaluate("(() => { const el = document.getElementById('round-replay-slider'); el.value = '1';"
                      " el.dispatchEvent(new Event('input', {bubbles: true})); })()")
        assert "Bought Grow Herd" in page.inner_text("#round-replay-markers")
        assert page.errors == []
        browser.close()
