"""Followed games (TODO Y-17, shared/update-pins.js): a badge beside What's New and a list on the
profile for a signed-in player, the picker on whats-new.html, and nothing at all signed out or with
an older server. Changelogs are the repository's own files."""
from __future__ import annotations

import json

import pytest

from conftest import ROOT, page_html  # noqa: F401  (keeps the shared fixtures importable the same way)

pytestmark = pytest.mark.browser

TOKEN = "localStorage.setItem('hub_bearer_token', 'tok-abc'); localStorage.setItem('hub-onboarding-seen', '1');"
PINS = {"pins": {"sol": "2000-01-01", "signal": "2999-01-01"}, "max": 60}


def newest(slug):
    data = json.loads((ROOT / "games" / slug / "changelog.json").read_text(encoding="utf-8"))
    return max(item["date"] for item in (data["changelog"] if isinstance(data, dict) else data))


def signed_in(harness, pins=PINS, **kw):
    h = harness(init_scripts=[TOKEN], **kw)
    h.api_responses[("GET", "/users/me")] = (200, {"username": "ana"})
    h.api_responses[("GET", "/users/me/saves")] = (200, [])
    if pins is not None:
        h.api_responses[("GET", "/users/me/pins")] = (200, pins)
    return h


def test_the_hub_marks_what_is_new_beside_the_whats_new_link(harness):
    h = signed_in(harness)
    h.goto("/index.html")
    h.page.wait_for_function("!document.getElementById('pins-badge').hidden", timeout=10000)
    assert h.page.text_content("#pins-badge") == "★1, 1 followed game updated"       # SOL only: Signal was followed later
    assert h.page.text_content("#pins-nav-badge").startswith("★1")
    assert h.errors == []


def test_signed_out_and_older_server_show_nothing(harness):
    h = harness(init_scripts=["localStorage.setItem('hub-onboarding-seen', '1');"])
    h.goto("/index.html")
    h.page.wait_for_timeout(500)
    assert h.page.is_hidden("#pins-badge") and not any(c[1] == "/users/me/pins" for c in h.api_calls)
    h = signed_in(harness, pins=None)
    h.goto("/whats-new.html")
    h.page.wait_for_timeout(500)
    assert h.page.is_hidden("#followed")
    assert h.errors == []


def test_whats_new_lists_followed_games_marks_them_seen_and_saves_a_tick(harness):
    h = signed_in(harness, size=(360, 740))
    h.api_responses[("PUT", "/users/me/pins")] = (200, {"pins": {**PINS["pins"], "canopy": "2026-12-24"}, "max": 60})
    h.goto("/whats-new.html")
    h.page.wait_for_selector("#followed:not([hidden])", timeout=10000)
    rows = h.page.locator("#followed .update-pins-list li")
    assert rows.count() == 2 and rows.first.inner_text().startswith("SOL")
    assert "New" in rows.first.inner_text() and "New" not in rows.nth(1).inner_text()
    assert h.page.evaluate("localStorage.getItem('update-pin-seen:sol')") == newest("sol")
    h.page.click("#followed summary")
    h.page.check("#followed input[value=canopy]")
    h.page.wait_for_function("document.querySelector('#followed [role=status]').textContent === 'Following Canopy.'")
    puts = [json.loads(c[2]) for c in h.api_calls if c[0] == "PUT" and c[1] == "/users/me/pins"]
    assert puts == [{"game": "canopy", "pinned": True}]
    assert h.page.locator("#followed .update-pins-list li", has_text="Canopy").count() == 1
    assert "New" not in h.page.locator("#followed .update-pins-list li", has_text="Canopy").inner_text()
    assert h.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert h.errors == []


def test_the_profile_shows_them_to_the_owner_only(harness):
    mine = {"username": "ana", "member_since": "2026-03-14", "favourite_game": None, "games": [], "badges": [], "streaks": [],
            "total_seconds": 0, "total_achievements": 0, "games_played": 0, "is_public": False}
    h = signed_in(harness)
    h.api_responses[("GET", "/users/me/profile")] = (200, mine)
    h.goto("/profile.html")
    h.page.wait_for_selector("#pf-pins:not([hidden])", timeout=10000)
    assert "SOL" in h.page.inner_text("#pf-pins") and "New" in h.page.inner_text("#pf-pins")

    h = harness()
    h.api_responses[("GET", "/profiles/mara")] = (200, dict(mine, username="mara"))
    h.goto("/profile.html?u=mara")
    h.page.wait_for_selector("#pf-card:not([hidden])")
    assert h.page.is_hidden("#pf-pins") and not any(c[1] == "/users/me/pins" for c in h.api_calls)
