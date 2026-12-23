"""Challenge links (TODO Z-2, shared/challenge.js) on the real Signal page, with the backend answered by
the test: a link opens the challenged puzzle and says what to beat, a finished run can be sent back and
turned into a new link, nothing is posted without a press, and the plain link works with no server."""

import json

import pytest
from browser_helpers import READY  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

SEED = "P-E4K7Q2"
CODE = "abcdEFGH_12"
CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*"}


def open_link(p, base, query, width=1280, height=800, server=True, signed_in=True):
    calls = []
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block")

    def api(route, request):
        path = request.url.split("fastapicloud.dev", 1)[1].split("?")[0]
        if request.method == "OPTIONS":
            return route.fulfill(status=204, headers=CORS)
        calls.append((request.method, path, request.post_data_json if request.post_data else None))
        status, body = 404, {"detail": "Not Found"}
        if server and request.method == "GET" and path == "/challenges/" + CODE:
            status, body = 200, {"game": "signal", "seed": SEED, "score": 5, "from": "alice", "can_answer": True}
        elif server and request.method == "POST" and path == "/challenges/" + CODE + "/results":
            status, body = 200, {"recorded": True, "beat": True}
        elif server and request.method == "POST" and path == "/challenges":
            status, body = 200, {"code": "newCODE_999"}
        return route.fulfill(status=status, headers=CORS, content_type="application/json", body=json.dumps(body))

    ctx.route("**/*fastapicloud*/**", api)
    if signed_in:
        ctx.add_init_script("localStorage.setItem('hub_bearer_token', 'tok-abc');")
    ctx.add_init_script("Object.defineProperty(navigator, 'clipboard', {configurable: true,"
                        " value: {writeText: (t) => { window.__copied = t; return Promise.resolve(); }}});")
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html" + query + "#play")
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_function("window.SignalPage.engineReady")
    return browser, page, calls


def win(page):
    """Ping once, mark the real transmitters and commit."""
    truth = page.evaluate("window.pyodide.runPython('import json, signal_runstate as r; "
                          "json.dumps([[t // 9, t % 9] for t in r._cur[\"puzzle\"].transmitters])')")
    page.evaluate("window.SignalApp.act({action: 'ping', r: 4, c: 4})")
    for r, c in json.loads(truth):
        page.evaluate("([r, c]) => window.SignalApp.act({action: 'mark', r, c})", [r, c])
    page.evaluate("window.SignalApp.act({action: 'commit'})")
    page.wait_for_selector("#challenge-slot:not([hidden])")


def posts(calls):
    return [c for c in calls if c[0] == "POST" and c[1].startswith("/challenges")]


def test_a_link_opens_that_puzzle_and_the_result_goes_back_only_when_pressed(base):
    with sync_playwright() as p:
        browser, page, calls = open_link(p, base, f"?challenge={SEED}&beat=9&c={CODE}")
        page.wait_for_function("window.SignalApp.getView().session.code === %s" % json.dumps(SEED))
        page.wait_for_function("document.querySelector('#challenge-banner').textContent.includes('alice')")
        assert "beat 5 pings" in page.inner_text("#challenge-banner")          # the server's number, not the link's
        win(page)
        assert "You beat it: 1 ping to alice's 5 pings." in page.inner_text("#challenge-slot")
        assert posts(calls) == []
        assert "They will see your username and this score." in page.inner_text("#challenge-slot")
        page.click("#challenge-slot button:has-text('Send my result to alice')")
        page.wait_for_function("document.querySelector('#challenge-slot').textContent.includes('Sent.')")
        assert posts(calls) == [("POST", f"/challenges/{CODE}/results", {"score": 1, "opt_in": True})]

        # pass it on, without and then with the friends box
        page.click("#challenge-slot button:has-text('Challenge a friend')")
        page.wait_for_function("window.__copied")
        link = page.evaluate("window.__copied")
        assert link.endswith(f"games/signal/index.html?challenge={SEED}&beat=1#play")
        assert len(posts(calls)) == 1                                           # box unticked: nothing stored
        page.check("#challenge-slot label:has-text('Show it to my friends') input")
        page.click("#challenge-slot button:has-text('Challenge a friend')")
        page.wait_for_function("window.__copied.includes('c=newCODE_999')")
        assert posts(calls)[-1] == ("POST", "/challenges", {"game": "signal", "seed": SEED, "score": 1, "opt_in": True, "audience": "friends"})
        assert page.page_errors == []
        browser.close()


def test_a_daily_link_on_a_phone_with_no_server_still_plays_and_compares(base):
    with sync_playwright() as p:
        browser, page, calls = open_link(p, base, "?challenge=2026-10-05%3Ahard&beat=1&c=" + CODE,
                                         width=360, height=740, server=False, signed_in=False)
        page.wait_for_function("window.SignalApp.getView().session.date === '2026-10-05' && window.SignalApp.getView().session.mode === 'hard'")
        assert "Challenge: beat 1 ping on this puzzle." in page.inner_text("#challenge-banner")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.evaluate("window.SignalApp.act({action: 'give_up'})")
        page.wait_for_selector("#challenge-slot:not([hidden])")
        assert "No score this time. The target was 1 ping." in page.inner_text("#challenge-slot")
        assert page.locator("#challenge-slot button").count() == 0 and posts(calls) == []
        assert page.page_errors == []
        browser.close()


def test_a_page_without_a_link_shows_no_banner_and_a_bad_link_is_ignored(base):
    with sync_playwright() as p:
        browser, page, calls = open_link(p, base, "?challenge=%3Cb%3E&beat=abc", signed_in=False)
        assert page.is_hidden("#challenge-banner") and page.is_hidden("#challenge-slot")
        assert [c for c in calls if c[1].startswith("/challenges")] == []
        assert page.page_errors == []
        browser.close()
