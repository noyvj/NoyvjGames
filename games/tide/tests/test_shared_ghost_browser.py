"""Z-3d2 in the real page: a stored best run is drawn as a labelled dashed line behind the graph after a reload, the
sentence and the off switch work, and nothing throws."""
import json

import pytest
from browser_helpers import READY, open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

RECORD = {"result": 30.0, "trace": {"v": 1, "turns": 6, "values": [100, 100, 100, 90, 80, 70], "label": "best run"}}


def test_the_ghost_line_the_sentence_and_the_switch_in_a_real_browser(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("(r) => localStorage.setItem('tide-ghost-v1', r)", json.dumps(RECORD))
        page.reload()
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_function("document.querySelector('#output-invest-button').textContent !== 'Loading...'")
        for _ in range(5):
            page.click("#advance-season-button")
        page.wait_for_function("document.querySelector('#season-display').innerText === 'Season 6'")
        assert page.locator("[data-testid=ghost-line]").count() == 1
        assert "Ghost: best run" in page.text_content("[data-testid=ghost-line]")
        sentence = page.inner_text("#ghost-note")
        assert sentence.startswith("Ghost: ") and "season 5" in sentence
        page.uncheck("#ghost-toggle")
        page.wait_for_function("document.querySelectorAll('[data-testid=ghost-line]').length === 0")
        assert page.is_hidden("#ghost-note")
        assert page.evaluate("localStorage.getItem('tide-ghost-on')") == "0"
        assert page.evaluate("document.querySelector('#ghost-toggle').getBoundingClientRect().height") >= 20
        assert page.page_errors == []
        browser.close()
