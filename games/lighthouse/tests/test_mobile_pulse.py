"""R4-LHMO-3: an optional pulse once per beam sweep, off by default."""

from pathlib import Path

import pytest
from browser_helpers import open_game

GAME_DIR = Path(__file__).resolve().parent.parent


def test_the_pulse_is_off_by_default_and_uses_no_timer():
    prefs = (GAME_DIR / "mobile-prefs.js").read_text(encoding="utf-8")
    assert 'control: "phone-pulse-checkbox", kind: "box", dflt: "off"' in prefs
    js = (GAME_DIR / "mobile-pulse.js").read_text(encoding="utf-8")
    assert "animationiteration" in js and "setInterval" not in js and "setTimeout" not in js


def test_one_pulse_per_sweep_only_when_chosen_on_a_phone(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        try:
            page.evaluate("window.__buzz = []; navigator.vibrate = function (n) { window.__buzz.push(n); return true; }; 0")
            sweep = "document.getElementById('beam').dispatchEvent(new AnimationEvent('animationiteration'))"
            page.evaluate(sweep)
            assert page.evaluate("window.__buzz") == []
            page.evaluate("document.getElementById('phone-pulse-checkbox').click()")
            page.evaluate(sweep)
            assert page.evaluate("window.__buzz") == [30]
            page.set_viewport_size({"width": 1280, "height": 800})
            page.evaluate(sweep)
            assert page.evaluate("window.__buzz") == [30]
            assert page.page_errors == []
        finally:
            browser.close()
