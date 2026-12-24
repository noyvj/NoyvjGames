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


def test_nudges_ask_and_answer(harness):
    data = {"wishes": [{"game": "canopy", "date": "2026-12-24", "from": ["mara"]}],
            "friends": [{"username": "ivo", "game": "signal", "date": "2026-12-24", "sent": False}], "max_wishes": 3}
    h = open_page(harness, {("GET", "/users/me/nudges"): data, ("POST", "/users/me/nudges"): {"sent": True},
                            ("PUT", "/users/me/nudges/wishes/sol"): data}, size=(360, 740))
    card = h.page.locator("#sc-nudges")
    card.wait_for()
    assert "mara sent you a nudge" in card.inner_text() and "ivo is stuck on Signal." in card.inner_text()
    h.page.click("#sc-nudges button:has-text('Ask my friends')")
    h.page.wait_for_function("document.querySelector('#sc-nudges .sc-status').textContent === 'Asked.'")
    h.page.click("#sc-nudges button:has-text('Send a nudge')")
    h.page.wait_for_function("document.querySelector('#sc-nudges .sc-status').textContent === 'Nudge sent.'")
    assert sent(h) == [("PUT", "/users/me/nudges/wishes/sol", {"opt_in": True}),
                       ("POST", "/users/me/nudges", {"username": "ivo", "game": "signal"})]
    assert h.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert h.errors == []


def test_gifts_give_and_shelf(harness):
    data = {"accept_gifts": False, "sent_today": False, "friends": ["mara"],
            "keepsakes": [{"game": "sol", "keepsake": "a pocket sun"}],
            "received": [{"id": "k1", "from": "<i>ivo</i>", "game": "canopy", "keepsake": "a seedling", "date": "2026-12-24"}]}
    h = open_page(harness, {("GET", "/users/me/gifts"): data, ("PUT", "/users/me/gifts/settings"): dict(data, accept_gifts=True),
                            ("POST", "/users/me/gifts"): dict(data, sent_today=True)}, size=(360, 740))
    card = h.page.locator("#sc-gifts")
    card.wait_for()
    assert "a seedling (Canopy) from <i>ivo</i>" in card.inner_text() and card.locator("i").count() == 0
    card.locator("input[type=checkbox]").check()
    h.page.wait_for_function("document.querySelector('#sc-gifts .sc-status').textContent === 'Saved.'")
    h.page.click("#sc-gifts button:has-text('Give it')")
    h.page.wait_for_function("document.querySelector('#sc-gifts .sc-status').textContent === 'Given.'")
    assert not h.page.is_visible("#sc-gifts form") and "Another one tomorrow" in card.inner_text()
    assert sent(h) == [("PUT", "/users/me/gifts/settings", {"accept_gifts": True}),
                       ("POST", "/users/me/gifts", {"username": "mara", "game": "sol"})]
    assert h.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert h.errors == []


BAR = {"month": "2026-12", "goal": 300, "total": 30, "percent": 10, "reached": False,
       "last_month": {"month": "2026-11", "total": 0, "reached": False}}


def test_the_community_bar_and_joining(harness):
    h = open_page(harness, {("GET", "/community"): BAR, ("GET", "/users/me/community"): {"joined": False, "mine_this_month": 0},
                            ("PUT", "/users/me/community"): {"joined": True, "mine_this_month": 2}}, size=(360, 740))
    card = h.page.locator("#sc-community")
    card.wait_for()
    assert "30 of 300 this month." in card.inner_text()
    assert card.locator("[role=progressbar]").get_attribute("aria-valuenow") == "30"
    card.locator("input[type=checkbox]").check()
    h.page.wait_for_function("document.querySelector('#sc-community').textContent.includes('You have added 2')")
    assert sent(h) == [("PUT", "/users/me/community", {"joined": True})]
    assert h.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert h.errors == []


def test_the_leaderboards_page_shows_the_bar_signed_out(harness):
    h = harness()
    h.api_responses[("GET", "/community")] = (200, BAR)
    h.goto("/leaderboards.html")
    card = h.page.locator("#sc-community")
    card.wait_for()
    assert "30 of 300" in card.inner_text() and card.locator("input").count() == 0
    assert not [c for c in h.api_calls if c[1].startswith("/users/me/community")] and h.errors == []
