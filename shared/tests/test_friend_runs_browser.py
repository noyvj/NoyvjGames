"""FY-55: run codes shared with friends, on friends.html and on the shared run-code boxes. The backend is
answered by the test: what is sent, what is shown, and that nothing appears signed out or on an older server."""

import json
import sys
from pathlib import Path

from conftest import page_html

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import run_code as rc  # noqa: E402

TOKEN = "localStorage.setItem('hub_bearer_token','tok-abc');"
THEIRS = rc.encode({"game": "aftermath", "score": 4210, "mode": "classic"})
MINE = rc.encode({"game": "tide", "score": 77})
SETTINGS = {"accept_requests": False, "share_activity": False, "profile_friends": False}
FRIENDS = {"settings": SETTINGS, "friends": [], "incoming": [], "outgoing": []}
PAGE = page_html('<script src="/shared/run-code.js"></script>',
                 '<div id="copy"></div><div id="paste"></div><script>'
                 'NoyvjRunCode.mountCopy("#copy", {game: "aftermath", run: {score: 12}});'
                 'NoyvjRunCode.mountPaste("#paste", {game: "aftermath"});</script>')


def sent(h):
    return [(c[0], c[1], json.loads(c[2]) if c[2] else None) for c in h.api_calls
            if "friend-runs" in c[1] and c[0] in ("PUT", "DELETE")]


def open_page(harness, signed_in=True, runs=None):
    h = harness(init_scripts=[TOKEN] if signed_in else [])
    h.pages["/t.html"] = PAGE
    if runs is not None:
        h.api_responses[("GET", "/users/me/friend-runs")] = (200, runs)
    h.goto()
    return h


def test_signed_out_there_is_no_share_button_and_no_request(harness):
    h = open_page(harness, signed_in=False)
    h.page.wait_for_selector(".noyvj-rc-code")
    assert h.page.query_selector(".noyvj-rc-share") is None and h.api_calls == [] and h.errors == []


def test_share_sends_only_the_code_and_friends_runs_can_be_viewed(harness):
    h = open_page(harness, runs={"mine": [], "friends": [{"username": "<i>mara</i>", "game": "aftermath", "code": THEIRS},
                                                        {"username": "junk", "game": "aftermath", "code": "RUN-NOPE"}]})
    h.page.wait_for_selector(".noyvj-rc-friends")
    text = h.page.inner_text(".noyvj-rc-friends")
    assert "<i>mara</i>: 4,210, classic mode" in text and "junk" not in text
    h.page.click(".noyvj-rc-friends button")
    h.page.wait_for_selector(".noyvj-rc-ghost")
    assert "4,210" in h.page.inner_text(".noyvj-rc-ghost")
    assert sent(h) == []
    h.api_responses[("PUT", "/users/me/friend-runs")] = (200, {"game": "aftermath", "code": "x"})
    h.page.click(".noyvj-rc-share")
    h.page.wait_for_function("document.querySelector('.noyvj-rc-copy .noyvj-rc-status').textContent.includes('friends can now see')")
    assert sent(h) == [("PUT", "/users/me/friend-runs", {"code": rc.encode({"game": "aftermath", "score": 12})})]
    assert h.page.eval_on_selector(".noyvj-rc-share", "e => e.offsetHeight") >= 44 and h.errors == []


def test_an_older_server_only_says_sharing_did_not_work(harness):
    h = open_page(harness)
    h.page.wait_for_selector(".noyvj-rc-share")
    h.page.click(".noyvj-rc-share")
    h.page.wait_for_function("document.querySelector('.noyvj-rc-copy .noyvj-rc-status').textContent.includes('copy the code')")
    assert h.page.query_selector(".noyvj-rc-friends") is None and h.errors == []


def test_friends_page_lists_runs_by_name_and_shares_removes_and_copies(harness):
    h = harness(init_scripts=[TOKEN], size=(360, 740))
    h.api_responses[("GET", "/users/me/friends")] = (200, FRIENDS)
    h.api_responses[("GET", "/users/me/friend-runs")] = (200, {
        "mine": [{"game": "tide", "code": MINE, "date": "2026-12-24"}],
        "friends": [{"username": "mara", "game": "aftermath", "code": THEIRS, "date": "2026-12-23"}]})
    h.goto("/friends.html")
    h.page.wait_for_selector("#fr-runs li")
    rows = h.page.eval_on_selector_all("#fr-runs > li", "els => els.map(e => e.textContent)")
    assert "You, Tide" in rows[0] and "Run: 77" in rows[0] and "mara, Aftermath" in rows[1] and "4,210" in rows[1]
    assert h.page.eval_on_selector("#fr-runs a", "a => a.getAttribute('href')").endswith("games/tide/index.html")
    h.api_responses[("PUT", "/users/me/friend-runs")] = (200, {"game": "tide", "code": MINE})
    h.page.fill("#fr-run-code", MINE)
    h.page.click("#fr-run-form button")
    h.page.wait_for_function("document.querySelector('#fr-run-status').textContent.startsWith('Shared')")
    h.api_responses[("DELETE", "/users/me/friend-runs/tide")] = (200, {"removed": True})
    h.page.click("#fr-runs button:has-text('Remove')")
    h.page.wait_for_function("document.querySelector('#fr-run-status').textContent === 'Removed.'")
    assert sent(h) == [("PUT", "/users/me/friend-runs", {"code": MINE}), ("DELETE", "/users/me/friend-runs/tide", None)]
    assert h.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth") and h.errors == []


def test_friends_page_hides_the_card_on_an_older_server(harness):
    h = harness(init_scripts=[TOKEN])
    h.api_responses[("GET", "/users/me/friends")] = (200, FRIENDS)
    h.goto("/friends.html")
    h.page.wait_for_selector("#fr-app:not([hidden])")
    assert h.page.is_hidden("#fr-runs-card") and h.errors == []
