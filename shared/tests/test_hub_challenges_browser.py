"""The hub's "Challenge news" strip (TODO Z-2, hub-challenges.js): shown only to a signed-in player with
an unread note, names written as text, dismissable, and gone as soon as they sign out."""
from __future__ import annotations

import pytest

from conftest import page_html  # noqa: F401  (keeps the shared fixtures importable the same way)

pytestmark = pytest.mark.browser

NOTES = {"created": [], "notes": [{
    "id": "r1", "code": "abcdEFGH_12", "game": "signal", "seed": "P-E4K7Q2", "from": "<img src=x>bea",
    "their_score": 1, "your_score": 4, "unit": "pings",
}]}
TOKEN = "localStorage.setItem('hub_bearer_token', 'tok-abc'); localStorage.setItem('hub-onboarding-seen', '1'); localStorage.setItem('tutorial-seen:hub', '1');"


@pytest.mark.parametrize("viewport", ["desktop", "phone"])
def test_a_note_shows_dismisses_and_marks_itself_read(harness, viewport):
    h = harness(init_scripts=[TOKEN], size=(360, 740) if viewport == "phone" else (1440, 900))
    h.api_responses[("GET", "/users/me")] = (200, {"username": "ana"})
    h.api_responses[("GET", "/users/me/saves")] = (200, [])
    h.api_responses[("GET", "/challenges")] = (200, NOTES)
    h.api_responses[("POST", "/challenges/seen")] = (200, {"seen": 1})
    h.goto("/index.html")
    item = h.page.locator("#challenge-news-list li")
    item.wait_for(timeout=10000)
    assert "<img src=x>bea beat your Signal challenge: 1 ping to your 4 pings." in item.inner_text()
    assert h.page.locator("#challenge-news-list img").count() == 0
    assert h.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    h.page.click("#challenge-news-list button")
    assert h.page.is_hidden("#challenge-news-section")
    h.page.wait_for_timeout(200)
    assert any(call[0] == "POST" and call[1] == "/challenges/seen" for call in h.api_calls)
    assert h.errors == []


def test_signed_out_or_an_older_server_shows_nothing_and_signing_out_hides_it(harness):
    h = harness(init_scripts=["localStorage.setItem('hub-onboarding-seen', '1');"])
    h.goto("/index.html")
    h.page.wait_for_timeout(500)
    assert h.page.is_hidden("#challenge-news-section")
    assert not any(call[1] == "/challenges" for call in h.api_calls)

    h = harness(init_scripts=[TOKEN])
    h.api_responses[("GET", "/users/me")] = (200, {"username": "ana"})
    h.api_responses[("GET", "/users/me/saves")] = (200, [])
    h.api_responses[("GET", "/challenges")] = (200, NOTES)
    h.goto("/index.html")
    h.page.locator("#challenge-news-list li").wait_for(timeout=10000)
    h.page.locator("#account-signout-button").dispatch_event("click")
    h.page.wait_for_function("document.querySelector('#challenge-news-section').hidden")
    assert h.page.locator("#challenge-news-list li").count() == 0
