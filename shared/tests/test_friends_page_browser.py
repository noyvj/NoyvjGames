"""friends.html / friends.js (planning/TODO.md Y-4) in headless Chromium with the backend answered by
the test: signed out, an older server, the switches (all off), requests, the list and phone width."""

import json

from conftest import page_html  # noqa: F401  (keeps the shared fixtures importable the same way)

TOKEN = "localStorage.setItem('hub_bearer_token','tok-abc');"
OFF = {"accept_requests": False, "share_activity": False, "profile_friends": False}
LIST = {
    "settings": OFF,
    "friends": [
        {"username": "mara", "shares": True, "last_played": {"game": "canopy", "date": "2026-12-23"}, "streak_days": 4, "profile_visible": True},
        {"username": "quiet", "shares": False, "last_played": None, "streak_days": None, "profile_visible": False},
    ],
    "incoming": [{"username": "<b>ivo</b>"}],
    "outgoing": [{"username": "pat"}],
}


def open_friends(harness, data=LIST, status=200, signed_in=True, **kw):
    h = harness(init_scripts=[TOKEN] if signed_in else [], **kw)
    if data is not None:
        h.api_responses[("GET", "/users/me/friends")] = (status, data)
    h.goto("/friends.html")
    return h


def calls(h):
    return [(c[0], c[1], json.loads(c[2]) if c[2] else None) for c in h.api_calls if c[1].startswith("/users/me/friends")]


def test_signed_out_asks_to_sign_in_and_calls_nothing(harness):
    h = open_friends(harness, signed_in=False)
    h.page.wait_for_function("document.querySelector('#fr-status').textContent.includes('account')")
    assert h.page.is_hidden("#fr-app") and calls(h) == [] and h.errors == []


def test_an_older_server_is_named_not_broken(harness):
    h = open_friends(harness, data=None)
    h.page.wait_for_function("document.querySelector('#fr-status').textContent.includes('not available yet')")
    assert h.page.is_hidden("#fr-app") and h.errors == []


def test_the_list_shows_only_what_each_friend_shares(harness):
    h = open_friends(harness)
    h.page.wait_for_selector("#fr-app:not([hidden])")
    assert not any(h.page.is_checked(i) for i in ("#fr-accept", "#fr-share", "#fr-profile"))
    rows = h.page.eval_on_selector_all("#fr-friends > li", "els => els.map(e => e.textContent)")
    assert "mara" in rows[0] and "Last played Canopy on 2026-12-23" in rows[0] and "4 days in a row" in rows[0]
    assert "quiet" in rows[1] and "Not sharing activity" in rows[1] and "Last played" not in rows[1]
    assert h.page.get_attribute("#fr-friends a", "href") == "profile.html?u=mara"
    assert "<b>ivo</b>" in h.page.inner_text("#fr-incoming")        # text, never markup
    assert "pat" in h.page.inner_text("#fr-outgoing")
    assert h.errors == []


def test_switches_accept_and_add_send_exactly_the_right_requests(harness):
    h = open_friends(harness)
    h.page.wait_for_selector("#fr-app:not([hidden])")
    h.api_responses[("PUT", "/users/me/friends/settings")] = (200, {"settings": {**OFF, "share_activity": True}})
    h.page.check("#fr-share")
    h.page.wait_for_function("document.querySelector('#fr-settings-status').textContent === 'Saved.'")
    h.api_responses[("POST", "/users/me/friends/pat/accept")] = (200, {"status": "friends"})
    h.api_responses[("POST", "/users/me/friends")] = (404, {"detail": "Nobody by that name is accepting friend requests."})
    h.page.fill("#fr-add-name", "ghost")
    h.page.click("#fr-add-form button")
    h.page.wait_for_function("document.querySelector('#fr-add-status').textContent.includes('Nobody by that name')")
    h.api_responses[("POST", "/users/me/friends")] = (200, {"status": "sent"})
    h.page.fill("#fr-add-name", "noor")
    h.page.click("#fr-add-form button")
    h.page.wait_for_function("document.querySelector('#fr-add-status').textContent === 'Request sent.'")
    sent = [c for c in calls(h) if c[0] != "GET"]
    assert sent == [("PUT", "/users/me/friends/settings", {"share_activity": True}),
                    ("POST", "/users/me/friends", {"username": "ghost"}),
                    ("POST", "/users/me/friends", {"username": "noor"})]


def test_a_failed_switch_goes_back(harness):
    h = open_friends(harness)
    h.page.wait_for_selector("#fr-app:not([hidden])")
    h.api_responses[("PUT", "/users/me/friends/settings")] = (500, {})
    h.page.click("#fr-accept")
    h.page.wait_for_function("document.querySelector('#fr-settings-status').textContent.includes('did not work')")
    assert not h.page.is_checked("#fr-accept")


def test_phone_width_has_no_sideways_scroll(harness):
    h = open_friends(harness, size=(360, 740), touch=True)
    h.page.wait_for_selector("#fr-app:not([hidden])")
    assert h.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert h.page.evaluate("[...document.querySelectorAll('.fr-button')].every(b => b.getBoundingClientRect().height >= 44)")
