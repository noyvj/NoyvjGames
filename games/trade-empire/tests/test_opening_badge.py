"""FY-42: the Blackout badge the game adds to the shared opening screen (settings.js; shared/ is untouched).

The engine is blocked here on purpose: the badge must be there before any save has loaded, from what this browser
remembers."""
import json

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

KEY = "trade-empire:blackout"


def _badge(p, base, stored, code="ABC123"):
    browser = p.chromium.launch()
    ctx = browser.new_context(service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    ctx.route("**/*pyodide*", lambda route: route.abort())
    script = "localStorage.setItem(%s, %s);" % (json.dumps(KEY), json.dumps(json.dumps(stored)))
    if code:
        script += "localStorage.setItem('savecode:trade-empire', %s);" % json.dumps(code)
    ctx.add_init_script(script)
    page = ctx.new_page()
    page.goto(base + "index.html")
    page.wait_for_selector("#opening-screen")
    page.wait_for_timeout(200)
    badge = page.query_selector("#opening-screen .trade-opening-badge")
    text = badge.inner_text() if badge else None
    kept = json.loads(page.evaluate("localStorage.getItem(%s)" % json.dumps(KEY)))
    browser.close()
    return text, kept


def test_the_opening_screen_says_blackout_is_on_and_a_dark_run_was_earned(base):
    with sync_playwright() as p:
        stored = {"on": True, "stamp": True}
        text, kept = _badge(p, base, stored)
        assert text == "\u25d0 Blackout mode on \u00b7 \u25d0 Dark run stamp earned"
        assert kept == stored          # nothing is rewritten while the screen is up


def test_no_badge_without_blackout_and_no_mode_line_without_a_game_to_continue(base):
    with sync_playwright() as p:
        assert _badge(p, base, {"on": False, "stamp": False})[0] is None
        assert _badge(p, base, {"on": True, "stamp": False}, code="")[0] is None
