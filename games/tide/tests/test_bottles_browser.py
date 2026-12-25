"""R4-PI-21 in a real browser against a stand-in backend (nothing is sent to the live one): the panel asks nothing
until used, a bottle link opens signed out and is kept only on a press, sending uses words from the fixed lists, and
the panel fits a narrow phone."""
import json

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import READY, base  # noqa: E402, F401

CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "authorization,content-type",
        "access-control-allow-methods": "GET,POST,DELETE"}


class FakeApi:
    def __init__(self):
        self.calls, self.sent, self.mine = [], [], []

    def __call__(self, route):
        req = route.request
        path = req.url.split("fastapicloud.dev")[-1]
        if req.method == "OPTIONS":
            return route.fulfill(status=204, headers=CORS)
        if path == "/bottles/ABCDEFGHJKLM":
            body = {"shell": "cowrie", "note": "heart"}
        elif path == "/users/me/bottles" and req.method == "GET":
            body = {"bottles": self.mine, "max": 10}
        elif path == "/users/me/bottles":
            self.sent.append(json.loads(req.post_data))
            self.mine = [dict(self.sent[-1], code="NPQR-STUV-WXYZ", date="2026-12-26")]
            body = {"bottles": self.mine, "max": 10}
        else:
            return route.abort()
        self.calls.append((req.method, path))
        route.fulfill(status=200, headers=CORS, content_type="application/json", body=json.dumps(body))


def press(page, selector):
    page.locator(selector).first.evaluate("e => { e.scrollIntoView({block: 'center'}); e.click(); }")


def start(p, base, api, width, height, page_name, hash_, token=False):  # noqa: F811
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block")
    ctx.route("**/*fastapicloud*/**", api)
    if token:
        ctx.add_init_script("localStorage.setItem('hub_bearer_token', 'test-token')")
    page = ctx.new_page()
    page.errors = []
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.goto(base + page_name + hash_)
    page.wait_for_function(READY, timeout=90000)
    return browser, page


@pytest.mark.parametrize("page_name,width,height", [("index.html", 320, 700), ("index.html", 1280, 800), ("pc.html", 1280, 800)])
def test_a_bottle_link_opens_signed_out_and_is_kept_on_a_press(base, page_name, width, height):  # noqa: F811
    api = FakeApi()
    with sync_playwright() as p:
        browser, page = start(p, base, api, width, height, page_name, "#bottle=ABCD-EFGH-JKLM")
        page.wait_for_selector("dialog.bottle-dialog[open]:not([hidden])")
        assert "Cowrie: Thinking of you" in page.inner_text("dialog.bottle-dialog")
        assert page.evaluate("localStorage.getItem('tide-bottles-v1')") is None
        press(page, "#bottle-keep")
        assert "Bottles kept: 1 · Shell kinds: 1 of 6" in page.text_content("#bottle-shelf")
        assert page.evaluate("window.location.hash") == ""
        assert page.locator("dialog.bottle-dialog").count() == 0
        assert [c for c in api.calls if "bottle" in c[1]] == [("GET", "/bottles/ABCDEFGHJKLM")]
        assert page.errors == []
        browser.close()


@pytest.mark.parametrize("width,height", [(320, 700), (1280, 800)])
def test_sending_picks_from_the_lists_and_fits_the_page(base, width, height):  # noqa: F811
    api = FakeApi()
    with sync_playwright() as p:
        browser, page = start(p, base, api, width, height, "index.html", "#play", token=True)
        assert not [c for c in api.calls if "bottle" in c[1]]
        page.evaluate("document.getElementById('bottle-panel').open = true")
        page.wait_for_selector("#bottle-cork", state="attached")
        press(page, "input[name=bottle-shell][value=whelk]")
        press(page, "input[name=bottle-note][value=boat]")
        press(page, "#bottle-cork")
        page.wait_for_function("document.querySelector('#bottle-send .bottle-code')")
        assert api.sent == [{"shell": "whelk", "note": "boat"}]
        assert page.evaluate("(() => { const b = document.getElementById('bottle-panel');"
                             " return b.scrollWidth <= b.clientWidth + 1"
                             " && document.documentElement.scrollWidth <= window.innerWidth + 1; })()")
        assert page.errors == []
        browser.close()


def test_with_the_server_away_the_game_is_unchanged(base):  # noqa: F811
    with sync_playwright() as p:
        browser, page = start(p, base, lambda route: route.abort(), 1280, 800, "index.html", "#bottle=ABCD-EFGH-JKLM")
        page.wait_for_function("document.querySelector('#bottle-message').textContent.startsWith(\"Bottles can't\")")
        press(page, "#advance-season-button")
        assert page.errors == []
        browser.close()
