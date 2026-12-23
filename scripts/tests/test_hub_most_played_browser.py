"""Y-23: the sort caption's "You play most" line comes from this device's own play log, and only from it.
Run from the repo root:  python3 -m pytest -q scripts/tests/test_hub_most_played_browser.py
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared" / "tests"))
from conftest import Harness  # noqa: E402

INDEX = (ROOT / "index.html").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def chromium():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as exc:  # no browser binary
            pytest.skip(f"Chromium unavailable: {exc}")
        yield browser
        browser.close()


def caption(chromium, store):
    init = ["localStorage.setItem(%s, %s)" % (json.dumps(k), json.dumps(v)) for k, v in store.items()]
    h = Harness(chromium, size=(360, 740), init_scripts=init)
    h.pages["/index.html"] = INDEX
    h.goto("/index.html")
    h.page.wait_for_selector(".title-card-expand", state="attached")
    h.page.wait_for_timeout(500)
    text = h.page.evaluate("(() => { const p = document.querySelector('#game-sort-leaders'); return p.hidden ? '' : p.textContent; })()")
    h.close()
    return text


def log(seconds):
    return json.dumps({"days": {"2026-10-01": {"s": seconds, "n": 1}}, "hours": [0] * 24})


def test_names_the_game_with_the_most_time_on_this_device(chromium):
    text = caption(chromium, {"play-log:sol": log(4000), "play-log:canopy": log(600), "play-log:grid": "not json"})
    assert "You play most: SOL (1 h 6 min on this device)" in text


@pytest.mark.parametrize("store", [{}, {"play-log:sol": log(30)}, {"play-log:sol": log(4000), "play-log:off": "1"}])
def test_says_nothing_without_a_usable_log(chromium, store):
    assert "You play most" not in caption(chromium, store)
