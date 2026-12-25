"""R4-CLP-9: friends' badges in a real browser against a stand-in backend (nothing is sent to the live one), plus the
checks that the server's lists match the page's and that badges.js writes only for a player who shares."""
import json
import re
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import READY  # noqa: E402

GAME = Path(__file__).resolve().parents[1]
SCRIPT = (GAME / "badges.js").read_text(encoding="utf-8")
CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "authorization,content-type",
        "access-control-allow-methods": "GET,PUT,DELETE"}


def test_every_built_set_has_a_badge_name_and_sharing_is_a_press():
    built = [e["folder"] for e in json.loads((GAME / "sets" / "index.json").read_text(encoding="utf-8"))["sets"]]
    names = re.findall(r'^    "([a-z-]+)": "', SCRIPT, re.M)
    assert set(built) <= set(names) and {p.stem for p in (GAME / "data").glob("*.json")} <= set(names)
    assert 'method: "POST"' not in SCRIPT and SCRIPT.count('call("PUT"') == 1
    assert "card && sets !== null" in SCRIPT      # the panel only updates a card the player already shared


class FakeApi:
    def __init__(self):
        self.calls, self.sent, self.card = [], [], {"shared": False, "code": None, "emblem": None, "sets": []}

    def __call__(self, route):
        req = route.request
        path = req.url.split("fastapicloud.dev")[-1]
        if req.method == "OPTIONS":
            return route.fulfill(status=204, headers=CORS)
        if path == "/badge-cards/ABCDEFGHJKLM":
            body = {"emblem": "owl", "sets": ["presidents-sample"]}
        elif path == "/users/me/badge-card" and req.method == "GET":
            body = self.card
        elif path == "/users/me/badge-card" and req.method == "PUT":
            self.sent.append(json.loads(req.post_data))
            self.card = dict(self.sent[-1], shared=True, code="NPQR-STUV-WXYZ")
            body = self.card
        elif path == "/users/me/badge-card":
            self.card = {"shared": False, "code": None, "emblem": None, "sets": []}
            body = {"removed": True}
        else:
            return route.abort()
        self.calls.append((req.method, path))
        route.fulfill(status=200, headers=CORS, content_type="application/json", body=json.dumps(body))


def press(page, selector):
    page.locator(selector).first.evaluate("e => { e.scrollIntoView({block: 'center'}); e.click(); }")


def start(p, base, api, width, token, hash_="#play"):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": 800}, service_workers="block")
    ctx.route("**/*fastapicloud*/**", api)
    if token:
        ctx.add_init_script("localStorage.setItem('hub_bearer_token', 'test-token')")
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda e: page.page_errors.append(str(e)))
    page.goto(base + "index.html" + hash_)
    return browser, page


@pytest.mark.parametrize("width", [320, 1280])
def test_sharing_adding_and_stopping(base, width):
    api = FakeApi()
    with sync_playwright() as p:
        browser, page = start(p, base, api, width, token=True)
        page.wait_for_function(READY, timeout=90000)
        assert not [c for c in api.calls if "badge" in c[1]]
        press(page, "#badges-toggle-button")
        page.wait_for_selector("#badges-share", state="attached")
        assert not api.sent
        page.wait_for_selector("#badges-panel[data-finished='']", state="attached")     # from app-34-finished.js
        press(page, "#badges-share")
        page.wait_for_function("document.querySelector('#badges-message').textContent.startsWith('Shared')")
        assert api.sent == [{"emblem": "lamp", "sets": []}]
        page.fill("#badges-code-input", "abcd-efgh-jklm")
        press(page, "#badges-add")
        page.wait_for_selector(".friend-list .friend-badge", state="attached")
        assert "Owl" in page.text_content(".friend-list") and "American presidency" in page.text_content(".friend-list")
        assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
        # a set finished later is added to an already shared card when the panel is next opened
        page.evaluate("document.getElementById('badges-panel').setAttribute('data-finished', 'presidents-sample')")
        press(page, "#badges-toggle-button")
        press(page, "#badges-toggle-button")
        page.wait_for_selector(".friend-mine .friend-badge", state="attached")
        for _ in range(100):      # the update is sent after the panel's own look at the card
            if len(api.sent) > 1:
                break
            page.wait_for_timeout(100)
        assert api.sent[-1] == {"emblem": "lamp", "sets": ["presidents-sample"]}
        page.wait_for_function("document.querySelector('#badges-stop')")
        press(page, "#badges-stop")
        page.wait_for_selector("#badges-share", state="attached")
        press(page, ".friend-list button")
        page.wait_for_function("document.querySelectorAll('.friend-list li').length === 0")
        assert page.page_errors == []
        browser.close()


def test_a_friend_link_fills_the_code_and_adds_only_on_a_press(base):
    api = FakeApi()
    with sync_playwright() as p:
        browser, page = start(p, base, api, 1280, token=False, hash_="#friend=ABCD-EFGH-JKLM")
        page.wait_for_function("document.querySelector('#badges-code-input')"
                               " && document.querySelector('#badges-code-input').value === 'ABCD-EFGH-JKLM'", timeout=30000)
        assert page.locator("#badges-panel:not([hidden])").count() == 1
        assert not api.calls
        press(page, "#badges-add")
        page.wait_for_selector(".friend-list .friend-badge", state="attached")
        assert api.calls == [("GET", "/badge-cards/ABCDEFGHJKLM")]
        assert page.page_errors == []
        browser.close()


def test_with_the_server_away_the_puzzle_still_plays(base):
    with sync_playwright() as p:
        browser, page = start(p, base, lambda route: route.abort(), 1280, token=True)
        page.wait_for_function(READY, timeout=90000)
        press(page, "#badges-toggle-button")
        page.wait_for_function("document.querySelector('#badges-message').textContent.startsWith(\"The friends list can't\")")
        assert page.locator("#tray .card").count() > 0
        assert page.page_errors == []
        browser.close()
