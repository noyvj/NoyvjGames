"""shared/social.js (planning/TODO.md QI-46 to QI-49) on friends.html, backend answered by the test."""

import json

from conftest import page_html  # noqa: F401  (keeps the shared fixtures importable the same way)

TOKEN = "localStorage.setItem('hub_bearer_token','tok-abc');"
FRIENDS = {"settings": {"accept_requests": False, "share_activity": False, "profile_friends": False},
           "friends": [], "incoming": [], "outgoing": []}
GROUP = {"id": "g1", "name": "Amber Otter", "owner": True, "code": "ABCD-EFGH-JKLM", "hide_score": False,
         "members": [{"username": "me", "you": True, "owner": True}, {"username": "<b>x</b>", "you": False, "owner": False}]}
BOARDS = {"boards": [{"game_id": "canopy", "board": "community_investment", "label": "Daily", "windows": ["alltime"], "unit": "growth"}]}


def open_page(harness, extra, size=None):
    h = harness(init_scripts=[TOKEN], **({"size": size} if size else {}))
    h.api_responses[("GET", "/users/me/friends")] = (200, FRIENDS)
    for key, value in extra.items():
        h.api_responses[key] = (200, value)
    h.goto("/friends.html")
    return h


def sent(h):
    return [(c[0], c[1], json.loads(c[2]) if c[2] else None) for c in h.api_calls if c[0] not in ("GET", "OPTIONS") and c[1] != "/users/me/settings"]


def test_groups_need_the_tick_and_show_names_as_text(harness):
    h = open_page(harness, {("GET", "/users/me/groups"): {"groups": [GROUP]}, ("GET", "/leaderboard"): BOARDS,
                            ("POST", "/users/me/groups"): GROUP,
                            ("GET", "/users/me/groups/g1/board/canopy/community_investment"): {
                                "entries": [{"rank": 1, "username": "me", "score": 4, "you": True}], "unit": "growth",
                                "window": "alltime", "hidden": False}}, size=(360, 740))
    card = h.page.locator("#sc-groups")
    card.wait_for()
    assert "ABCD-EFGH-JKLM" in card.inner_text() and "<b>x</b>" in card.inner_text() and card.locator("b").count() == 0
    h.page.click("#sc-groups button:has-text('Make a group')")
    assert "Tick the first box" in card.inner_text() and sent(h) == []
    card.locator("input[type=checkbox]").nth(0).check()
    h.page.click("#sc-groups button:has-text('Make a group')")
    h.page.wait_for_function("document.querySelector('#sc-groups .sc-status').textContent.startsWith('Group made')")
    assert sent(h) == [("POST", "/users/me/groups", {"opt_in": True, "hide_score": False})]
    h.page.click("#sc-groups button:has-text('Show table')")
    h.page.wait_for_selector("#sc-groups .sc-table li")
    assert h.page.inner_text("#sc-groups .sc-table li") == "me (you): 4 growth"
    assert h.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert h.errors == []


def test_an_older_server_hides_the_cards(harness):
    h = open_page(harness, {})
    h.page.wait_for_selector("#fr-app:not([hidden])")
    h.page.wait_for_timeout(300)
    assert h.page.locator(".sc-card:visible").count() == 0 and h.errors == []
