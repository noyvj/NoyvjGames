"""Y-11: hub-activity.js, on a page holding the lobby's own section markup. The backend is answered by the test."""

import json
import re
from pathlib import Path

from conftest import page_html

ROOT = Path(__file__).resolve().parents[2]
INDEX = (ROOT / "index.html").read_text(encoding="utf-8")
SECTION = re.search(r'<section id="activity-section".*?</section>', INDEX, re.S).group(0)
CARD = ('<div class="title-card"><span class="title-card-name">Tide</span>'
        '<div class="review-widget" data-game-slug="tide"></div></div>')
PAGE = page_html('<link rel="stylesheet" href="/style.css">',
                 CARD + '<details id="more-for-you"><summary>More for you</summary>' + SECTION + '</details>'
                 '<script src="/hub-activity.js"></script>')
TOKEN = "localStorage.setItem('hub_bearer_token','tok-abc');"
FEED = {"days": 7, "lines": [
    {"kind": "player", "username": "<b>mara</b>", "game": "tide", "day": "2026-12-23", "achievements": 2, "profile": True},
    {"kind": "saves", "game": "tide", "count": 5},
    {"kind": "saves", "game": "not-a-game", "count": 9},
]}


def open_page(harness, feed=FEED, signed_in=False, **kw):
    h = harness(init_scripts=[TOKEN] if signed_in else [], **kw)
    h.pages["/t.html"] = PAGE
    if feed is not None:
        h.api_responses[("GET", "/activity")] = (200, feed)
    h.goto()
    return h


def test_nothing_is_fetched_until_opened_then_lines_are_text_only(harness):
    h = open_page(harness, size=(360, 740))
    assert h.api_calls == []
    h.page.click("summary")
    h.page.wait_for_selector("#activity-section:not([hidden])")
    rows = h.page.eval_on_selector_all("#activity-list li", "els => els.map(e => e.textContent)")
    assert rows == ["<b>mara</b> played Tide on 2026-12-23, 2 achievements so far.", "5 saved games of Tide were played."]
    assert h.page.query_selector("#activity-list b") is None and h.page.is_hidden("#activity-opt")
    assert h.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert [c[1] for c in h.api_calls] == ["/activity"] and h.errors == []


def test_signed_in_players_can_switch_their_name_on(harness):
    h = harness(init_scripts=[TOKEN])
    h.pages["/t.html"] = PAGE
    h.api_responses[("GET", "/activity")] = (200, {"days": 7, "lines": []})
    h.api_responses[("GET", "/users/me/activity")] = (200, {"show_username": False})
    h.api_responses[("PUT", "/users/me/activity")] = (200, {"show_username": True})
    h.goto()
    h.page.click("summary")
    h.page.wait_for_selector("#activity-opt:not([hidden])")
    assert "Nothing to show yet" in h.page.inner_text("#activity-list") and not h.page.is_checked("#activity-show-name")
    h.page.check("#activity-show-name")
    h.page.wait_for_function("document.querySelector('#activity-status').textContent.includes('can now appear')")
    assert [json.loads(c[2]) for c in h.api_calls if c[0] == "PUT"] == [{"show_username": True}] and h.errors == []


def test_an_older_server_leaves_the_section_hidden(harness):
    h = open_page(harness, feed=None)
    h.page.click("summary")
    h.page.wait_for_timeout(300)
    assert h.page.is_hidden("#activity-section") and h.errors == []
