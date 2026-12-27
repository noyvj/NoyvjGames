"""Desktop Settings, Controls section: it must fill in without script errors, and Reset must work."""

import json

import pytest

from browser_helpers import open_game


@pytest.mark.parametrize("saved", [None, {"arm": "1,2", "standby": "q"}])
def test_controls_fill_in_and_reset(base, saved):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        if saved:
            page.evaluate("s => localStorage.setItem('heist-controls', s)", json.dumps(saved))
        page.goto(base + "pc.html#play")
        page.wait_for_selector("#settings-panel", state="attached")
        page.evaluate("document.getElementById('settings-panel').hidden = false")
        page.wait_for_selector("#ctrl-arm", state="attached")
        assert page.input_value("#ctrl-standby") == ("q" if saved else "s")
        page.evaluate("document.getElementById('reset-controls-button').click()")
        assert page.input_value("#ctrl-arm") == "1,2,3,4,5,6,7,8,9"
        assert page.page_errors == []
        browser.close()
